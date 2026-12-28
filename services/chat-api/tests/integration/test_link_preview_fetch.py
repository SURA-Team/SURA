"""Busca da previa contra um servidor HTTP local (SPEC-032, T040; cenarios 2.1, 2.2, 2.3 e
2.5; ADR-051, item 2).

O servidor sobe em `127.0.0.1`, numa porta alta, e e alcancado pelo nome `pagina-de-teste`,
liberado por `CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS` (so em `local` e `test`). O nome
liberado dispensa a conferencia do endereco e da porta (decisao da Tech Lead,
2026-12-14). Um resolvedor de teste leva o nome ao `127.0.0.1`: nada sai para a internet.

A pagina acima de 512 KB segue a pesquisa, R6 (o ADR-051 nao decide): a leitura para em
512 KB e usa o que veio. Os dados alem desse ponto nao sao lidos, e a pagina fica sem
previa.

Nao usa o banco: roda sem `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from link_preview_fakes import (
    FakeImageFetcher,
    InMemoryUnitOfWork,
    RecordingLinkPreviewLog,
)

from chat_api.application.link_preview_service import LinkPreviewService
from chat_api.domain.link_preview import FetchFailureCategory, LinkPreviewStatus
from chat_api.domain.permissions import Principal
from chat_api.infrastructure.link_preview.image_memory_cache import ImageMemoryCache
from chat_api.infrastructure.link_preview.pillow_image_recoder import PillowImageRecoder
from chat_api.infrastructure.link_preview.safe_fetcher import (
    USER_AGENT,
    SafeFetcher,
    SafePageFetcher,
    outbound_policy_from_settings,
)
from chat_api.settings import ChatSettings, load_chat_settings

TEST_HOST = "pagina-de-teste"
PAGE_MAX = 512 * 1024
HEAD = (
    "<html><head><title>Titulo do title</title>"
    '<meta property="og:title" content="Escala da semana">'
    '<meta property="og:description" content="Plantões de 8 a 14 de dezembro.">'
    '<meta property="og:image" content="/capa.png">'
    "</head><body>ok</body></html>"
)
ANA = Principal(user_id="u-1", permissions=())


class _Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self) -> None:
        super().__init__(("127.0.0.1", 0), _Handler)
        self.requests: list[tuple[str, dict[str, str]]] = []


class _Handler(BaseHTTPRequestHandler):
    server: _Server

    def log_message(self, format: str, *args: object) -> None:
        return

    def do_GET(self) -> None:
        self.server.requests.append((self.path, {k.lower(): v for k, v in self.headers.items()}))
        port = self.server.server_address[1]
        if self.path == "/pagina":
            self._html(HEAD)
        elif self.path == "/sem-dados":
            self._html("<html><head></head><body>so texto</body></html>")
        elif self.path == "/erro":
            self._html("<html><head><title>Erro</title></head></html>", status=500)
        elif self.path == "/lenta":
            time.sleep(3.5)
            self._html(HEAD)
        elif self.path == "/grande-com-dados-no-fim":
            # Os dados so depois dos 512 KB: a leitura para antes deles.
            filler = "<!--" + "x" * (PAGE_MAX + 1024) + "-->"
            self._html("<html>" + filler + HEAD[len("<html>"):])
        elif self.path == "/grande-com-dados-no-comeco":
            self._html(HEAD.replace("</body>", "x" * (PAGE_MAX * 2) + "</body>"))
        elif self.path == "/json":
            self._send(200, b'{"title": "x"}', "application/json")
        elif self.path == "/redireciona-com-cookie":
            self.send_response(302)
            self.send_header("Location", f"http://{TEST_HOST}:{port}/pagina")
            self.send_header("Set-Cookie", "sessao=abc; Path=/")
            self.end_headers()
        elif self.path == "/redireciona-para-interno":
            self.send_response(302)
            self.send_header("Location", f"http://127.0.0.1:{port}/interno")
            self.end_headers()
        elif self.path == "/redireciona-para-interno-80":
            self.send_response(302)
            self.send_header("Location", "http://127.0.0.1/interno")
            self.end_headers()
        else:
            self._html("nao achou", status=404)

    def _html(self, body: str, status: int = 200) -> None:
        self._send(status, body.encode("utf-8"), "text/html; charset=utf-8")

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        try:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            # A busca parou de ler (512 KB ou prazo): o cliente fechou a conexao.
            pass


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


def _settings() -> ChatSettings:
    return load_chat_settings(
        {"SURA_ENV": "test", "CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS": TEST_HOST}
    )


def _resolver(host: str, port: int) -> list[str]:
    # O nome de teste vai ao servidor local; nenhum outro nome e resolvido.
    if host == TEST_HOST:
        return ["127.0.0.1"]
    raise OSError("nome desconhecido no teste")


def _service() -> tuple[LinkPreviewService, RecordingLinkPreviewLog]:
    settings = _settings()
    policy = outbound_policy_from_settings(settings)
    page_fetcher = SafePageFetcher(SafeFetcher(policy, resolver=_resolver), settings.link_preview)
    log = RecordingLinkPreviewLog()
    service = LinkPreviewService(
        InMemoryUnitOfWork(),
        settings.link_preview,
        policy,
        page_fetcher,
        FakeImageFetcher(),
        PillowImageRecoder(),
        ImageMemoryCache(),
        log,
    )
    return service, log


def _url(server: _Server, path: str) -> str:
    return f"http://{TEST_HOST}:{server.server_address[1]}{path}"


def test_cenario_2_1_pagina_com_dados_vira_ready_em_menos_de_2_5_segundos(
    server: _Server,
) -> None:
    service, _ = _service()

    started = time.monotonic()
    result = service.create_link_preview(ANA, _url(server, "/pagina"), correlation_id=None)
    elapsed = time.monotonic() - started

    assert result.status is LinkPreviewStatus.READY
    assert elapsed < 2.5
    assert result.preview is not None
    assert result.preview.title == "Escala da semana"
    assert result.preview.description == "Plantões de 8 a 14 de dezembro."
    assert result.preview.has_image is True


@pytest.mark.parametrize(
    ("path", "category"),
    [
        ("/lenta", FetchFailureCategory.TIMEOUT),
        ("/sem-dados", FetchFailureCategory.NO_DATA),
        ("/erro", FetchFailureCategory.HTTP_ERROR),
        ("/grande-com-dados-no-fim", FetchFailureCategory.NO_DATA),
        ("/json", FetchFailureCategory.NOT_HTML),
    ],
    ids=["lenta", "sem-dados", "erro-500", "grande-demais", "nao-html"],
)
def test_cenario_2_2_pagina_sem_previa_vira_unavailable(
    server: _Server, path: str, category: FetchFailureCategory
) -> None:
    service, log = _service()

    started = time.monotonic()
    result = service.create_link_preview(ANA, _url(server, path), correlation_id=None)

    assert result.status is LinkPreviewStatus.UNAVAILABLE
    assert result.preview is None
    assert log.fetches[-1]["category"] is category
    # O prazo total de 2,5 s vale tambem para a pagina lenta.
    assert time.monotonic() - started < 3.4


def test_pagina_grande_com_os_dados_no_comeco_usa_o_que_veio(server: _Server) -> None:
    service, _ = _service()

    result = service.create_link_preview(
        ANA, _url(server, "/grande-com-dados-no-comeco"), correlation_id=None
    )

    assert result.status is LinkPreviewStatus.READY


@pytest.mark.parametrize(
    "path", ["/redireciona-para-interno", "/redireciona-para-interno-80"]
)
def test_cenario_2_3_redirecionamento_para_127_0_0_1_fora_da_lista_vira_unavailable(
    server: _Server, path: str
) -> None:
    service, log = _service()

    result = service.create_link_preview(ANA, _url(server, path), correlation_id=None)

    assert result.status is LinkPreviewStatus.UNAVAILABLE
    assert log.fetches[-1]["category"] is FetchFailureCategory.BLOCKED
    assert log.fetches[-1]["redirects"] == 1
    # Nenhum pedido chegou ao destino interno.
    assert [requested for requested, _ in server.requests] == [path]


def test_cenario_2_5_servidor_nao_recebe_dados_do_colaborador(server: _Server) -> None:
    service, _ = _service()

    result = service.create_link_preview(
        ANA, _url(server, "/redireciona-com-cookie"), correlation_id="corr-secreta"
    )

    assert result.status is LinkPreviewStatus.READY
    assert [path for path, _ in server.requests] == ["/redireciona-com-cookie", "/pagina"]
    for _, headers in server.requests:
        assert headers["user-agent"] == USER_AGENT
        assert headers["accept-language"] == "pt-BR"
        for forbidden in ("cookie", "authorization", "referer", "x-correlation-id"):
            assert forbidden not in headers
        assert "u-1" not in " ".join(headers.values())
        assert "corr-secreta" not in " ".join(headers.values())
