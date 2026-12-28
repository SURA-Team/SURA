"""Nenhum dado sensivel nos logs da previa de link (SPEC-032, T078; constituicao,
principio IV; pesquisa R13).

Repete, com o log de verdade (`LinkPreviewLog`) e valores marcados, os caminhos dos testes
de integracao de T040 a T044 e procura nos registros capturados o endereco pedido (com um
token na consulta), o endereco da imagem, o titulo, a descricao, o texto da mensagem e o
access token. Os registros sao capturados em `Logger.callHandlers`, antes dos handlers,
como no teste da SPEC-024 (`test_no_sensitive_data_in_logs.py`): entram tambem os loggers
que nao propagam ao raiz.

O nivel do logger raiz fica em WARNING, o padrao do Python, que o `chat-api` nao muda
(nem `main.py` nem o Compose configuram o raiz). Com o raiz em INFO ou DEBUG, o `httpx`
registraria o endereco completo de cada busca (`HTTP Request: GET ...`): por decisao da
Tech Lead (2026-12-14), `create_app` deixa o `httpx` e o `httpcore` em WARNING, e o
ultimo teste confere isso com o raiz em INFO.

- Sem banco: a busca contra o servidor HTTP local (T040: pronta, indisponivel e
  redirecionamento barrado), o *DNS rebinding* (T041) e a imagem com a previa em memoria
  (T043: servida, da memoria e recusada). Rodam sem `CHAT_TEST_POSTGRES_URL`.
- Com banco: pedido pela rota, envio com a previa (T042), imagem pela rota (T043) e a
  limpeza da rotina (T044). Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import dataclasses
import logging
import threading
import uuid
from collections.abc import Iterator
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

import httpcore
import pytest
from chat_app import ChatTestApp, FakeUsers, jwt_token
from chat_database import requires_postgres
from chat_realtime import create_group, now, unit_of_work
from link_preview_fakes import InMemoryUnitOfWork, png_bytes
from sqlalchemy import Engine

from chat_api.api.dependencies import get_chat_settings
from chat_api.api.link_preview_dependencies import (
    get_link_preview_image_cache,
    get_link_preview_image_fetcher,
    get_link_preview_page_fetcher,
)
from chat_api.application.link_preview_service import (
    LinkPreviewNotFoundError,
    LinkPreviewService,
)
from chat_api.application.member_reconciliation import MemberReconciliation
from chat_api.application.member_sync_service import MemberSyncService
from chat_api.domain.link_preview import LinkPreview, LinkPreviewStatus
from chat_api.domain.outbound_address import OutboundPolicy
from chat_api.domain.permissions import Principal
from chat_api.infrastructure.link_preview.image_memory_cache import ImageMemoryCache
from chat_api.infrastructure.link_preview.link_preview_log import LinkPreviewLog
from chat_api.infrastructure.link_preview.pillow_image_recoder import PillowImageRecoder
from chat_api.infrastructure.link_preview.safe_fetcher import (
    SafeFetcher,
    SafeHTTPTransport,
    SafeImageFetcher,
    SafePageFetcher,
    outbound_policy_from_settings,
)
from chat_api.infrastructure.link_preview.safe_network_backend import SafeNetworkBackend
from chat_api.main import create_app
from chat_api.settings import ChatSettings, LinkPreviewSettings, load_chat_settings

TEST_HOST = "pagina-de-teste"
REBINDING_HOST = "rebinding.exemplo.com"
PREVIEWS = "/api/v1/chat/link-previews"
IMAGE = "/api/v1/chat/link-previews/{}/image"
MESSAGES = "/api/v1/chat/conversations/{}/messages"
ANA = Principal(user_id="u-1", permissions=())
BRUNO = Principal(user_id="u-2", permissions=())


class _Secrets:
    """Valores marcados, novos a cada teste."""

    def __init__(self) -> None:
        self.path = f"/pagina-sigilosa-{uuid.uuid4()}"
        self.query_token = f"token-da-consulta-{uuid.uuid4()}"
        self.image_path = f"/capa-sigilosa-{uuid.uuid4()}.png"
        self.title = f"Titulo sigiloso {uuid.uuid4()}"
        self.description = f"Descricao sigilosa {uuid.uuid4()}"

    def page(self) -> str:
        return (
            f"<html><head><title>{self.title}</title>"
            f'<meta property="og:title" content="{self.title}">'
            f'<meta property="og:description" content="{self.description}">'
            f'<meta property="og:image" content="{self.image_path}">'
            "</head><body>ok</body></html>"
        )


class _Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, secrets: _Secrets) -> None:
        super().__init__(("127.0.0.1", 0), _Handler)
        self.secrets = secrets


class _Handler(BaseHTTPRequestHandler):
    server: _Server

    def log_message(self, format: str, *args: object) -> None:
        return

    def do_GET(self) -> None:
        secrets = self.server.secrets
        path = urlsplit(self.path).path
        port = self.server.server_address[1]
        if path == secrets.path:
            self._send(200, secrets.page().encode("utf-8"), "text/html; charset=utf-8")
        elif path == secrets.image_path:
            self._send(200, png_bytes((1200, 600)), "image/png")
        elif path == secrets.path + "/erro":
            self._send(500, b"<html><head><title>Erro</title></head></html>", "text/html")
        elif path == secrets.path + "/json":
            self._send(200, b'{"title": "x"}', "application/json")
        elif path == secrets.path + "/interno":
            self.send_response(302)
            self.send_header("Location", f"http://127.0.0.1:{port}{secrets.path}")
            self.end_headers()
        else:
            self._send(404, b"nao achou", "text/plain")

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


@pytest.fixture
def secrets() -> _Secrets:
    return _Secrets()


@pytest.fixture
def server(secrets: _Secrets) -> Iterator[_Server]:
    instance = _Server(secrets)
    thread = threading.Thread(target=instance.serve_forever, daemon=True)
    thread.start()
    try:
        yield instance
    finally:
        instance.shutdown()
        instance.server_close()


@pytest.fixture
def captured_logs(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[str]]:
    """Cada registro de log de qualquer logger, com o raiz no padrao (WARNING)."""

    yield from _capture(monkeypatch, logging.WARNING)


@pytest.fixture
def captured_logs_root_info(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[str]]:
    """Como `captured_logs`, com o raiz em INFO."""

    yield from _capture(monkeypatch, logging.INFO)


def _capture(monkeypatch: pytest.MonkeyPatch, root_level: int) -> Iterator[list[str]]:
    lines: list[str] = []
    formatter = logging.Formatter("%(name)s %(levelname)s %(message)s")
    original = logging.Logger.callHandlers

    def capture(self: logging.Logger, record: logging.LogRecord) -> None:
        lines.append(formatter.format(record))
        original(self, record)

    monkeypatch.setattr(logging.Logger, "callHandlers", capture)
    # A migracao do banco de teste (`fileConfig` do alembic) desliga os loggers que ja
    # existiam; todos voltam a registrar durante o teste.
    disabled = [
        logger
        for logger in logging.Logger.manager.loggerDict.values()
        if isinstance(logger, logging.Logger) and logger.disabled
    ]
    for logger in disabled:
        logger.disabled = False
    previous = logging.root.level
    logging.root.setLevel(root_level)
    yield lines
    logging.root.setLevel(previous)
    for logger in disabled:
        logger.disabled = True


def _resolver(host: str, port: int) -> list[str]:
    if host == TEST_HOST:
        return ["127.0.0.1"]
    raise OSError("nome desconhecido no teste")


def _settings() -> ChatSettings:
    return load_chat_settings(
        {"SURA_ENV": "test", "CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS": TEST_HOST}
    )


def _url(server: _Server, path: str) -> str:
    return f"http://{TEST_HOST}:{server.server_address[1]}{path}?token={server.secrets.query_token}"


def _sensitive(server: _Server, *urls: str) -> dict[str, str]:
    secrets = server.secrets
    values = {
        "caminho do endereco pedido": secrets.path,
        "token na consulta": secrets.query_token,
        "caminho da imagem": secrets.image_path,
        "titulo": secrets.title,
        "descricao": secrets.description,
    }
    for index, url in enumerate(urls):
        values[f"endereco pedido {index + 1}"] = url
    return values


def _assert_absent(lines: list[str], sensitive: dict[str, str]) -> None:
    text = "\n".join(lines)
    found = [name for name, value in sensitive.items() if value and value in text]
    assert not found, f"Valores sensiveis no log: {', '.join(found)}"


def _service(
    page_fetcher: SafePageFetcher | None = None,
) -> tuple[LinkPreviewService, InMemoryUnitOfWork]:
    settings = _settings()
    policy = outbound_policy_from_settings(settings)
    unit_of_work_ = InMemoryUnitOfWork()
    service = LinkPreviewService(
        unit_of_work_,
        settings.link_preview,
        policy,
        page_fetcher
        or SafePageFetcher(SafeFetcher(policy, resolver=_resolver), settings.link_preview),
        SafeImageFetcher(SafeFetcher(policy, resolver=_resolver), settings.link_preview),
        PillowImageRecoder(),
        ImageMemoryCache(),
        LinkPreviewLog(env="test"),
    )
    return service, unit_of_work_


def test_busca_e_imagem_sem_banco_nao_registram_dados_sensiveis(
    server: _Server, captured_logs: list[str]
) -> None:
    service, _ = _service()
    ready_url = _url(server, server.secrets.path)
    unavailable_urls = [
        _url(server, server.secrets.path + suffix) for suffix in ("/erro", "/json", "/interno")
    ]

    ready = service.create_link_preview(ANA, ready_url, correlation_id="corr-1")
    assert ready.status is LinkPreviewStatus.READY
    assert ready.preview is not None
    assert ready.preview.has_image is True
    for url in unavailable_urls:
        result = service.create_link_preview(ANA, url, correlation_id="corr-1")
        assert result.status is LinkPreviewStatus.UNAVAILABLE

    # Imagem: buscada, depois da memoria, e recusada a quem nao pediu (T043).
    service.get_link_preview_image(ANA, ready.preview.id, correlation_id="corr-1")
    service.get_link_preview_image(ANA, ready.preview.id, correlation_id="corr-1")
    with pytest.raises(LinkPreviewNotFoundError):
        service.get_link_preview_image(BRUNO, ready.preview.id, correlation_id="corr-1")

    # A captura funciona: as linhas dos dois eventos estao la.
    text = "\n".join(captured_logs)
    assert text.count("chat_link_preview_fetch") == 4
    assert text.count("chat_link_preview_image") == 3
    _assert_absent(captured_logs, _sensitive(server, ready_url, *unavailable_urls))


class _AlternatingResolver:
    """Publico na primeira consulta, interno nas seguintes (T041)."""

    def __init__(self) -> None:
        self.calls = 0

    def __call__(self, host: str, port: int) -> list[str]:
        self.calls += 1
        return ["93.184.216.34"] if self.calls == 1 else ["127.0.0.1"]


class _RefusingBackend(httpcore.NetworkBackend):
    """Recusa toda conexao: nada sai da maquina."""

    def connect_tcp(self, *args: object, **kwargs: object) -> httpcore.NetworkStream:
        raise httpcore.ConnectError("conexao recusada no teste")

    def connect_unix_socket(self, *args: object, **kwargs: object) -> httpcore.NetworkStream:
        raise httpcore.ConnectError("sem socket unix no teste")

    def sleep(self, seconds: float) -> None:
        return


def test_rebinding_nao_registra_o_endereco(
    secrets: _Secrets, captured_logs: list[str]
) -> None:
    policy = OutboundPolicy.build()
    resolver = _AlternatingResolver()
    fetcher = SafePageFetcher(
        SafeFetcher(
            policy,
            transport_factory=lambda deadline: SafeHTTPTransport(
                SafeNetworkBackend(
                    policy, deadline=deadline, resolver=resolver, inner=_RefusingBackend()
                )
            ),
        ),
        LinkPreviewSettings(),
    )
    service, _ = _service(fetcher)
    url = f"http://{REBINDING_HOST}{secrets.path}?token={secrets.query_token}"

    for _ in range(2):
        result = service.create_link_preview(ANA, url, correlation_id="corr-1")
        assert result.status is LinkPreviewStatus.UNAVAILABLE

    assert resolver.calls == 2
    assert "\n".join(captured_logs).count("chat_link_preview_fetch") == 2
    _assert_absent(
        captured_logs,
        {
            "endereco pedido": url,
            "caminho do endereco pedido": secrets.path,
            "token na consulta": secrets.query_token,
        },
    )


@pytest.fixture
def app(chat_app: ChatTestApp, server: _Server) -> ChatTestApp:
    """O app com o servidor local liberado e a busca de verdade, com o log de verdade."""

    fastapi_app = chat_app.client.app
    base = fastapi_app.dependency_overrides[get_chat_settings]()  # type: ignore[attr-defined]
    settings = dataclasses.replace(
        base,
        link_preview=dataclasses.replace(base.link_preview, test_allowed_hosts=(TEST_HOST,)),
    )
    policy = outbound_policy_from_settings(settings)
    cache = ImageMemoryCache()
    overrides = fastapi_app.dependency_overrides  # type: ignore[attr-defined]
    overrides[get_chat_settings] = lambda: settings
    overrides[get_link_preview_image_cache] = lambda: cache
    overrides[get_link_preview_page_fetcher] = lambda: SafePageFetcher(
        SafeFetcher(policy, resolver=_resolver), settings.link_preview
    )
    overrides[get_link_preview_image_fetcher] = lambda: SafeImageFetcher(
        SafeFetcher(policy, resolver=_resolver), settings.link_preview
    )
    for user_id in ("u-1", "u-2", "u-3"):
        chat_app.users.put(user_id)
    return chat_app


@requires_postgres
def test_rotas_envio_e_limpeza_nao_registram_dados_sensiveis(
    app: ChatTestApp, clean_engine: Engine, server: _Server, captured_logs: list[str]
) -> None:
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    access_token = jwt_token("u-1", session_id=f"sessao-{uuid.uuid4()}")
    headers = {"Authorization": f"Bearer {access_token}"}
    other_headers = {"Authorization": f"Bearer {jwt_token('u-3')}"}
    url = _url(server, server.secrets.path)
    blocked_url = _url(server, server.secrets.path + "/interno")

    created = app.client.post(PREVIEWS, json={"url": url}, headers=headers)
    assert created.status_code == 200, created.text
    assert created.json()["data"]["status"] == "ready"
    preview_id = created.json()["data"]["preview"]["id"]
    blocked = app.client.post(PREVIEWS, json={"url": blocked_url}, headers=headers)
    assert blocked.json()["data"]["status"] == "unavailable"

    # Envio com a previa e repeticao do mesmo `id`, que sai sem previa (T042).
    body = f"Texto sigiloso {uuid.uuid4()} {url}"
    other_body = f"Outro texto sigiloso {uuid.uuid4()} {url}"
    sent = app.client.post(
        MESSAGES.format(conversation_id),
        json={"clientMessageId": str(uuid.uuid4()), "body": body, "linkPreviewId": preview_id},
        headers=headers,
    )
    assert sent.status_code == 201, sent.text
    assert sent.json()["data"]["linkPreview"]["id"] == preview_id
    again = app.client.post(
        MESSAGES.format(conversation_id),
        json={
            "clientMessageId": str(uuid.uuid4()),
            "body": other_body,
            "linkPreviewId": preview_id,
        },
        headers=headers,
    )
    assert again.status_code == 201, again.text
    assert "linkPreview" not in again.json()["data"]

    # Imagem: buscada, da memoria e recusada a quem nao participa (T043).
    assert app.client.get(IMAGE.format(preview_id), headers=headers).status_code == 200
    assert app.client.get(IMAGE.format(preview_id), headers=headers).status_code == 200
    assert app.client.get(IMAGE.format(preview_id), headers=other_headers).status_code == 404

    # Limpeza da rotina com uma previa vencida sem mensagem (T044).
    with unit_of_work(clean_engine)() as repos:
        repos.link_previews.add(
            LinkPreview.unavailable(
                id=str(uuid.uuid4()),
                requested_by_user_id="u-1",
                url=url,
                created_at=now() - timedelta(hours=2),
                ttl_seconds=3600,
            )
        )
    report = MemberReconciliation(
        FakeUsers(), unit_of_work(clean_engine), MemberSyncService(unit_of_work(clean_engine))
    ).run_pass("corr-1")
    assert report.expired_link_previews_deleted == 1

    text = "\n".join(captured_logs)
    assert "chat_link_preview_fetch" in text
    assert "chat_link_preview_image" in text
    sensitive = _sensitive(server, url, blocked_url)
    sensitive.update(
        {
            "texto da mensagem": body,
            "texto da repeticao": other_body,
            "access token": access_token,
            "claims do access token": access_token.split(".")[1],
        }
    )
    _assert_absent(captured_logs, sensitive)


def test_com_o_raiz_em_info_o_httpx_nao_registra_o_endereco(
    server: _Server, captured_logs_root_info: list[str]
) -> None:
    # Ao subir, o app deixa `httpx` e `httpcore` em WARNING (decisao da Tech Lead,
    # 2026-12-14).
    create_app()
    service, _ = _service()
    url = _url(server, server.secrets.path)

    result = service.create_link_preview(ANA, url, correlation_id="corr-1")

    assert result.status is LinkPreviewStatus.READY
    _assert_absent(captured_logs_root_info, _sensitive(server, url))
