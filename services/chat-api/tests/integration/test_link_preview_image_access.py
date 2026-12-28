"""Quem ve a imagem da previa (SPEC-032, T043; DEC-017 q3; ADR-019; pesquisa R8).

- a previa pendente, so quem pediu;
- a da mensagem, o participante que entrou ate o envio;
- 404 `LINK_PREVIEW_NOT_FOUND` para quem entrou depois, para quem nao participa e para
  quem saiu (o contrato e o ADR-019 revisto pelo #208 exigem participacao vigente);
- a imagem recodificada vem de um servidor HTTP local, liberado por
  `CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS`, e o segundo pedido sai da memoria sem nova busca.

O nome `pagina-de-teste` vai ao `127.0.0.1` por um resolvedor de teste: nada sai para a
internet. Roda com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import dataclasses
import io
import threading
import uuid
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_realtime import add_member, create_group, now, unit_of_work
from link_preview_fakes import png_bytes
from PIL import Image
from sqlalchemy import Engine

from chat_api.api.dependencies import get_chat_settings
from chat_api.api.link_preview_dependencies import (
    get_link_preview_image_cache,
    get_link_preview_image_fetcher,
)
from chat_api.domain.link_preview import LinkPreview, PageMetadata
from chat_api.domain.participation import LeftReason
from chat_api.infrastructure.link_preview.image_memory_cache import ImageMemoryCache
from chat_api.infrastructure.link_preview.safe_fetcher import (
    SafeFetcher,
    SafeImageFetcher,
    outbound_policy_from_settings,
)

pytestmark = requires_postgres

TEST_HOST = "pagina-de-teste"
IMAGE = "/api/v1/chat/link-previews/{}/image"
MESSAGES = "/api/v1/chat/conversations/{}/messages"
URL = "https://exemplo.com.br/escala"


class _Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self) -> None:
        super().__init__(("127.0.0.1", 0), _Handler)
        self.image_hits = 0


class _Handler(BaseHTTPRequestHandler):
    server: _Server

    def log_message(self, format: str, *args: object) -> None:
        return

    def do_GET(self) -> None:
        if self.path == "/capa.png":
            self.server.image_hits += 1
            body = png_bytes((1200, 600))
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
        else:
            body = b"nao achou"
            self.send_response(404)
            self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


@pytest.fixture
def server() -> Iterator[_Server]:
    instance = _Server()
    thread = threading.Thread(target=instance.serve_forever, daemon=True)
    thread.start()
    try:
        yield instance
    finally:
        instance.shutdown()
        instance.server_close()


def _resolver(host: str, port: int) -> list[str]:
    if host == TEST_HOST:
        return ["127.0.0.1"]
    raise OSError("nome desconhecido no teste")


@pytest.fixture
def app(chat_app: ChatTestApp, server: _Server) -> ChatTestApp:
    """O app com o servidor local liberado e a busca da imagem de verdade."""

    fastapi_app = chat_app.client.app
    base = fastapi_app.dependency_overrides[get_chat_settings]()  # type: ignore[attr-defined]
    settings = dataclasses.replace(
        base,
        link_preview=dataclasses.replace(base.link_preview, test_allowed_hosts=(TEST_HOST,)),
    )
    cache = ImageMemoryCache()
    fastapi_app.dependency_overrides[get_chat_settings] = lambda: settings  # type: ignore[attr-defined]
    fastapi_app.dependency_overrides[get_link_preview_image_cache] = lambda: cache  # type: ignore[attr-defined]
    fastapi_app.dependency_overrides[get_link_preview_image_fetcher] = lambda: SafeImageFetcher(  # type: ignore[attr-defined]
        SafeFetcher(outbound_policy_from_settings(settings), resolver=_resolver),
        settings.link_preview,
    )
    chat_app.users.put("u-1")
    chat_app.users.put("u-2")
    chat_app.users.put("u-3")
    chat_app.users.put("u-4")
    return chat_app


def _preview(engine: Engine, server: _Server, user_id: str = "u-1") -> str:
    preview_id = str(uuid.uuid4())
    image_url = f"http://{TEST_HOST}:{server.server_address[1]}/capa.png"
    with unit_of_work(engine)() as repos:
        repos.link_previews.add(
            LinkPreview.ready(
                id=preview_id,
                requested_by_user_id=user_id,
                url=URL,
                metadata=PageMetadata(title="Escala", image_url=image_url),
                created_at=now(),
                ttl_seconds=3600,
            )
        )
    return preview_id


def _image(app: ChatTestApp, preview_id: str, user_id: str) -> Any:
    return app.client.get(IMAGE.format(preview_id), headers=token(user_id))


def _assert_not_found(response: Any) -> None:
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "LINK_PREVIEW_NOT_FOUND"


def _send_with_preview(app: ChatTestApp, conversation_id: str, preview_id: str) -> None:
    response = app.client.post(
        MESSAGES.format(conversation_id),
        json={"clientMessageId": str(uuid.uuid4()), "body": URL, "linkPreviewId": preview_id},
        headers=token("u-1"),
    )
    assert response.status_code == 201, response.text
    assert response.json()["data"]["linkPreview"]["id"] == preview_id


def test_previa_pendente_so_para_quem_pediu(
    app: ChatTestApp, clean_engine: Engine, server: _Server
) -> None:
    preview_id = _preview(clean_engine, server)

    assert _image(app, preview_id, "u-1").status_code == 200
    _assert_not_found(_image(app, preview_id, "u-2"))


def test_previa_da_mensagem_para_quem_entrou_ate_o_envio(
    app: ChatTestApp, clean_engine: Engine, server: _Server
) -> None:
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    preview_id = _preview(clean_engine, server)
    _send_with_preview(app, conversation_id, preview_id)
    add_member(clean_engine, conversation_id, "u-3")

    assert _image(app, preview_id, "u-1").status_code == 200
    assert _image(app, preview_id, "u-2").status_code == 200
    # Entrou depois do envio (DEC-017 q3) e nao participa.
    _assert_not_found(_image(app, preview_id, "u-3"))
    _assert_not_found(_image(app, preview_id, "u-4"))


def test_quem_saiu_da_conversa_recebe_404(
    app: ChatTestApp, clean_engine: Engine, server: _Server
) -> None:
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    preview_id = _preview(clean_engine, server)
    _send_with_preview(app, conversation_id, preview_id)
    assert _image(app, preview_id, "u-2").status_code == 200

    with unit_of_work(clean_engine)() as repos:
        repos.conversations.close_participation(conversation_id, "u-2", now(), LeftReason.LEFT)

    _assert_not_found(_image(app, preview_id, "u-2"))


def test_imagem_recodificada_do_servidor_local_e_segundo_pedido_da_memoria(
    app: ChatTestApp, clean_engine: Engine, server: _Server
) -> None:
    preview_id = _preview(clean_engine, server)

    first = _image(app, preview_id, "u-1")
    second = _image(app, preview_id, "u-1")

    assert first.status_code == second.status_code == 200
    assert first.headers["content-type"] == "image/jpeg"
    with Image.open(io.BytesIO(first.content)) as decoded:
        assert decoded.format == "JPEG"
        assert decoded.size == (800, 400)
    assert second.content == first.content
    assert server.image_hits == 1
