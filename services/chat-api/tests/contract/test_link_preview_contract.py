"""Contrato de `createLinkPreview` (SPEC-032, T037; cenarios 2.1, 2.2 e 2.3).

200 com `ready` (com `preview` e `expiresAt`) e com `unavailable` (sem `preview`); 400
`VALIDATION_ERROR` em `url`; 400 para campo desconhecido; 409 para o colaborador que nao
esta ativo no Chat. Conferido contra o Contrato OpenAPI de Chat. A busca e um duble: nada
sai para a rede. Roda com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_realtime import now, unit_of_work
from contract_schemas import assert_openapi_schema
from link_preview_fakes import (
    PAGE_WITH_DATA,
    LinkPreviewFakes,
    install_link_preview_fakes,
)
from sqlalchemy import Engine, text

from chat_api.domain.member import MemberState, MemberStatus

pytestmark = requires_postgres

LINK_PREVIEWS = "/api/v1/chat/link-previews"
URL = "https://exemplo.com.br/escala"


@pytest.fixture
def fakes(chat_app: ChatTestApp) -> LinkPreviewFakes:
    fakes = install_link_preview_fakes(chat_app.client.app)
    fakes.pages.pages[URL] = PAGE_WITH_DATA
    return fakes


def _post(chat_app: ChatTestApp, payload: dict[str, Any], user_id: str = "u-1") -> Any:
    return chat_app.client.post(LINK_PREVIEWS, json=payload, headers=token(user_id))


def _rows(engine: Engine) -> int:
    with engine.connect() as connection:
        return connection.execute(text("SELECT count(*) FROM link_previews")).scalar_one()


def _assert_result(payload: dict[str, Any]) -> dict[str, Any]:
    assert payload["success"] is True
    assert set(payload) == {"success", "data"}
    assert_openapi_schema(payload["data"], "LinkPreviewResult")
    return payload["data"]


def test_cenario_2_1_ready_com_preview_e_expires_at(
    chat_app: ChatTestApp, clean_engine: Engine, fakes: LinkPreviewFakes
) -> None:
    response = _post(chat_app, {"url": URL})

    assert response.status_code == 200
    data = _assert_result(response.json())
    assert data["status"] == "ready"
    assert data["url"] == URL
    assert data["expiresAt"].endswith("Z")
    preview = data["preview"]
    assert_openapi_schema(preview, "LinkPreview")
    assert preview["url"] == URL
    assert preview["title"] == "Escala da semana"
    assert preview["siteName"] == "Exemplo"
    assert preview["hasImage"] is True
    # O endereco da imagem na origem nunca sai do servidor.
    assert PAGE_WITH_DATA.image_url not in response.text
    assert _rows(clean_engine) == 1


@pytest.mark.parametrize(
    "url",
    ["https://pagina-sem-dados.exemplo.com.br/", "http://10.0.0.1/", "https://exemplo.com.br:8443/"],
    ids=["falha-da-busca", "endereco-interno", "porta"],
)
def test_cenarios_2_2_e_2_3_unavailable_sem_preview_e_sem_motivo(
    chat_app: ChatTestApp, clean_engine: Engine, fakes: LinkPreviewFakes, url: str
) -> None:
    response = _post(chat_app, {"url": url})

    assert response.status_code == 200
    data = _assert_result(response.json())
    assert data == {"status": "unavailable", "url": url}


@pytest.mark.parametrize(
    "payload",
    [
        {"url": "ftp://exemplo.com.br/arquivo"},
        {"url": "https://"},
        {"url": "https://exemplo.com.br/" + "a" * 2048},
        {"url": ""},
        {},
    ],
    ids=["ftp", "sem-servidor", "acima-de-2048", "vazia", "sem-url"],
)
def test_url_invalida_responde_400_em_url(
    chat_app: ChatTestApp, clean_engine: Engine, fakes: LinkPreviewFakes, payload: dict[str, Any]
) -> None:
    response = _post(chat_app, payload)

    assert response.status_code == 400
    body = response.json()
    assert_openapi_schema(body, "Error")
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["details"] == {"field": "url"}
    assert fakes.pages.calls == []
    assert _rows(clean_engine) == 0


def test_campo_desconhecido_responde_400(
    chat_app: ChatTestApp, clean_engine: Engine, fakes: LinkPreviewFakes
) -> None:
    response = _post(chat_app, {"url": URL, "title": "forjado"})

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": "title"}
    assert fakes.pages.calls == []


def test_colaborador_nao_ativo_responde_409(
    chat_app: ChatTestApp, clean_engine: Engine, fakes: LinkPreviewFakes
) -> None:
    with unit_of_work(clean_engine)() as repos:
        repos.members.save("u-9", MemberState(MemberStatus.INACTIVE, None, now()), now())

    response = _post(chat_app, {"url": URL}, user_id="u-9")

    assert response.status_code == 409
    body = response.json()
    assert_openapi_schema(body, "Error")
    assert body["error"]["code"] == "CONVERSATION_ACTION_NOT_ALLOWED"
    assert fakes.pages.calls == []
    assert _rows(clean_engine) == 0


def test_sem_token_responde_401(
    chat_app: ChatTestApp, clean_engine: Engine, fakes: LinkPreviewFakes
) -> None:
    response = chat_app.client.post(LINK_PREVIEWS, json={"url": URL})

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"
