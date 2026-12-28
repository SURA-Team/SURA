"""Contrato de `getLinkPreviewImage` (SPEC-032, T038).

200 `image/jpeg` com `Cache-Control: private, max-age=600` e `X-Content-Type-Options:
nosniff`; 404 `LINK_PREVIEW_NOT_FOUND` com o corpo de erro do contrato, o mesmo em todos
os casos sem imagem (ADR-019). A busca da imagem e um duble: nada sai para a rede. Roda
com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import io
import uuid
from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from contract_schemas import assert_openapi_schema
from link_preview_fakes import (
    PAGE_WITH_DATA,
    LinkPreviewFakes,
    install_link_preview_fakes,
    png_bytes,
)
from PIL import Image
from sqlalchemy import Engine

from chat_api.domain.link_preview import PageMetadata

pytestmark = requires_postgres

LINK_PREVIEWS = "/api/v1/chat/link-previews"
IMAGE = "/api/v1/chat/link-previews/{}/image"
URL = "https://exemplo.com.br/escala"
URL_WITHOUT_IMAGE = "https://exemplo.com.br/sem-imagem"


@pytest.fixture
def fakes(chat_app: ChatTestApp) -> LinkPreviewFakes:
    fakes = install_link_preview_fakes(chat_app.client.app)
    fakes.pages.pages[URL] = PAGE_WITH_DATA
    fakes.pages.pages[URL_WITHOUT_IMAGE] = PageMetadata(title="Só título")
    assert PAGE_WITH_DATA.image_url is not None
    fakes.images.images[PAGE_WITH_DATA.image_url] = png_bytes((1600, 400))
    return fakes


def _preview_id(chat_app: ChatTestApp, url: str = URL, user_id: str = "u-1") -> str:
    response = chat_app.client.post(LINK_PREVIEWS, json={"url": url}, headers=token(user_id))
    assert response.status_code == 200, response.text
    return response.json()["data"]["preview"]["id"]


def _image(chat_app: ChatTestApp, preview_id: str, user_id: str = "u-1") -> Any:
    return chat_app.client.get(IMAGE.format(preview_id), headers=token(user_id))


def test_200_image_jpeg_com_os_cabecalhos_do_contrato(
    chat_app: ChatTestApp, clean_engine: Engine, fakes: LinkPreviewFakes
) -> None:
    response = _image(chat_app, _preview_id(chat_app))

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    assert response.headers["cache-control"] == "private, max-age=600"
    assert response.headers["x-content-type-options"] == "nosniff"
    with Image.open(io.BytesIO(response.content)) as decoded:
        assert decoded.format == "JPEG"
        assert max(decoded.size) == 800


def test_404_link_preview_not_found_igual_em_todos_os_casos(
    chat_app: ChatTestApp, clean_engine: Engine, fakes: LinkPreviewFakes
) -> None:
    with_image = _preview_id(chat_app)
    without_image = _preview_id(chat_app, URL_WITHOUT_IMAGE)

    responses = [
        _image(chat_app, without_image),
        _image(chat_app, str(uuid.uuid4())),
        _image(chat_app, "nao-e-uuid"),
        # Previa pendente de outra pessoa.
        _image(chat_app, with_image, user_id="u-2"),
    ]

    bodies = []
    for response in responses:
        assert response.status_code == 404
        body = response.json()
        assert_openapi_schema(body, "Error")
        assert body["error"]["code"] == "LINK_PREVIEW_NOT_FOUND"
        bodies.append(body)
    assert all(body == bodies[0] for body in bodies)


def test_sem_token_responde_401(
    chat_app: ChatTestApp, clean_engine: Engine, fakes: LinkPreviewFakes
) -> None:
    response = chat_app.client.get(IMAGE.format(uuid.uuid4()))

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"
