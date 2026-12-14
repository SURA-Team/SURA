"""Busca segura da previa com transporte e resolvedor simulados (SPEC-032, T032).

Cenarios 2.2, 2.3 e 2.5; FR-007; caso de borda do link encurtado. Nenhum teste acessa a
rede: o transporte e o `httpx.MockTransport`, ou o `SafeNetworkBackend` sobre um *backend*
simulado do `httpcore` que devolve respostas prontas e registra o que recebeu.
"""

from __future__ import annotations

import time
from collections.abc import Callable

import httpcore
import httpx
import pytest
from sura_common.tracing import CORRELATION_ID_HEADER

from chat_api.domain.link_preview import FetchFailureCategory, LinkFetchError
from chat_api.domain.outbound_address import BlockReason, OutboundPolicy
from chat_api.infrastructure.link_preview.safe_fetcher import (
    USER_AGENT,
    SafeFetcher,
    SafeHTTPTransport,
    SafeImageFetcher,
    SafePageFetcher,
)
from chat_api.infrastructure.link_preview.safe_network_backend import SafeNetworkBackend
from chat_api.settings import LinkPreviewSettings

POLICY = OutboundPolicy.build(blocked_hosts=("sura.example.com",))
SETTINGS = LinkPreviewSettings()
PUBLIC_IP = "93.184.216.34"
HTML = '<html><head><meta property="og:title" content="Titulo"></head></html>'


def _fetcher_with(handler: Callable[[httpx.Request], httpx.Response]) -> SafeFetcher:
    return SafeFetcher(POLICY, transport_factory=lambda deadline: httpx.MockTransport(handler))


def _page(fetcher: SafeFetcher, url: str = "https://www.example.com/a", **changes):
    settings = LinkPreviewSettings(**changes) if changes else SETTINGS
    return SafePageFetcher(fetcher, settings).fetch_page(url)


def _failure(callable_: Callable[[], object]) -> LinkFetchError:
    with pytest.raises(LinkFetchError) as caught:
        callable_()
    return caught.value


def _html(content: bytes | str = HTML, **headers: str) -> httpx.Response:
    return httpx.Response(
        200, headers={"Content-Type": "text/html; charset=utf-8", **headers}, content=content
    )


# --- Cabecalhos de saida (cenario 2.5, FR-007) ---------------------------------------


def test_saida_sem_dados_do_colaborador_e_com_user_agent_fixo() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.path == "/a":
            return httpx.Response(
                302,
                headers={"Location": "/destino", "Set-Cookie": "sessao=abc; Path=/"},
            )
        return _html(**{"Set-Cookie": "outra=def"})

    fetcher = _fetcher_with(handler)
    _page(fetcher)
    _page(fetcher)

    assert len(seen) == 4
    for request in seen:
        names = {name.lower() for name in request.headers}
        assert "cookie" not in names
        assert "authorization" not in names
        assert "referer" not in names
        assert CORRELATION_ID_HEADER.lower() not in names
        assert request.headers["User-Agent"] == USER_AGENT == "SURA-Previa-de-Link/1.0"
        assert request.headers["Accept-Language"] == "pt-BR"


def test_cliente_nao_le_proxy_nem_credenciais_do_ambiente(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.interno:3128")
    monkeypatch.setenv("HTTP_PROXY", "http://proxy.interno:3128")
    created: list[httpx.Client] = []
    original_init = httpx.Client.__init__

    def spy(self: httpx.Client, *args, **kwargs) -> None:
        original_init(self, *args, **kwargs)
        created.append(self)

    monkeypatch.setattr(httpx.Client, "__init__", spy)
    _page(_fetcher_with(lambda request: _html()))

    assert created and all(client.trust_env is False for client in created)
    assert created[0].follow_redirects is False


def test_transporte_seguro_nao_usa_proxy_do_ambiente(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.interno:3128")
    transport = SafeHTTPTransport(SafeNetworkBackend(POLICY))

    assert isinstance(transport._pool, httpcore.ConnectionPool)
    transport.close()


# --- Redirecionamentos (cenario 2.3, link encurtado) -------------------------------------


def test_segue_ate_3_redirecionamentos() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        step = int(request.url.params.get("passo", "0"))
        if step < 3:
            return httpx.Response(301, headers={"Location": f"/r?passo={step + 1}"})
        return _html()

    page = _page(_fetcher_with(handler))

    assert page.metadata.title == "Titulo"
    assert page.redirects == 3


def test_quarto_redirecionamento_vira_indisponivel() -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        return httpx.Response(302, headers={"Location": f"/r{len(calls)}"})

    failure = _failure(lambda: _page(_fetcher_with(handler)))

    assert failure.category is FetchFailureCategory.HTTP_ERROR
    assert failure.redirects == 3
    assert len(calls) == 4


@pytest.mark.parametrize(
    ("location", "reason"),
    [
        ("http://127.0.0.1/admin", BlockReason.PRIVATE_ADDRESS),
        ("http://169.254.169.254/latest/meta-data/", BlockReason.PRIVATE_ADDRESS),
        ("http://[::ffff:10.0.0.1]/", BlockReason.PRIVATE_ADDRESS),
        ("https://api.sura.example.com/api/v1/me", BlockReason.SURA_HOST),
        ("http://www.example.com:8080/", BlockReason.PORT),
        ("file:///etc/passwd", BlockReason.SCHEME),
    ],
)
def test_redirecionamento_para_endereco_bloqueado_nao_conecta(
    location: str, reason: BlockReason
) -> None:
    hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        return httpx.Response(302, headers={"Location": location})

    failure = _failure(lambda: _page(_fetcher_with(handler), "https://encurtador.example/x"))

    assert failure.category is FetchFailureCategory.BLOCKED
    assert failure.block_reason is reason
    assert hosts == ["encurtador.example"]


def test_endereco_pedido_bloqueado_nao_conecta() -> None:
    calls: list[httpx.Request] = []
    failure = _failure(
        lambda: _page(
            _fetcher_with(lambda request: calls.append(request) or _html()),
            "http://10.0.0.1/",
        )
    )

    assert failure.category is FetchFailureCategory.BLOCKED
    assert calls == []


# --- Tamanho, tipo, erro e tempo (cenario 2.2) ----------------------------------------


def test_leitura_da_pagina_para_em_512_kb() -> None:
    sent = {"bytes": 0}

    def stream():
        head = b"<html><head><title>Grande</title></head><body>"
        sent["bytes"] += len(head)
        yield head
        for _ in range(64):
            sent["bytes"] += 64 * 1024
            yield b"x" * (64 * 1024)

    fetcher = _fetcher_with(
        lambda request: httpx.Response(
            200, headers={"Content-Type": "text/html"}, content=stream()
        )
    )
    resource = fetcher.fetch(
        "https://www.example.com/",
        timeout_seconds=2.5,
        max_bytes=SETTINGS.page_max_bytes,
        max_redirects=3,
        accept="text/html",
        html_only=True,
        truncate=True,
    )

    assert SETTINGS.page_max_bytes == 512 * 1024
    assert len(resource.body) == 512 * 1024
    assert resource.truncated is True
    assert sent["bytes"] < 4 * 1024 * 1024
    assert _page(fetcher).metadata.title == "Grande"


def test_imagem_acima_do_limite_vira_indisponivel() -> None:
    fetcher = _fetcher_with(
        lambda request: httpx.Response(
            200, headers={"Content-Type": "image/png"}, content=b"x" * 2048
        )
    )
    images = SafeImageFetcher(fetcher, LinkPreviewSettings(image_max_bytes=1024))

    assert (
        _failure(lambda: images.fetch_image("https://cdn.example.com/i.png")).category
        is FetchFailureCategory.TOO_LARGE
    )
    big_declared = _fetcher_with(
        lambda request: httpx.Response(
            200, headers={"Content-Length": "999999999"}, content=b"x"
        )
    )
    assert (
        _failure(
            lambda: SafeImageFetcher(big_declared, SETTINGS).fetch_image(
                "https://cdn.example.com/i.png"
            )
        ).category
        is FetchFailureCategory.TOO_LARGE
    )


def test_imagem_dentro_do_limite_volta_inteira() -> None:
    fetcher = _fetcher_with(
        lambda request: httpx.Response(200, headers={"Content-Type": "text/plain"}, content=b"abc")
    )

    assert SafeImageFetcher(fetcher, SETTINGS).fetch_image("https://cdn.example.com/i") == b"abc"


@pytest.mark.parametrize(
    "content_type", ["application/json", "image/png", "text/plain", "application/pdf", ""]
)
def test_tipo_diferente_de_html_vira_indisponivel(content_type: str) -> None:
    fetcher = _fetcher_with(
        lambda request: httpx.Response(200, headers={"Content-Type": content_type}, content=HTML)
    )

    assert _failure(lambda: _page(fetcher)).category is FetchFailureCategory.NOT_HTML


def test_xhtml_e_aceito() -> None:
    fetcher = _fetcher_with(
        lambda request: httpx.Response(
            200, headers={"Content-Type": "application/xhtml+xml"}, content=HTML
        )
    )

    assert _page(fetcher).metadata.title == "Titulo"


@pytest.mark.parametrize("status", [404, 500, 503, 302])
def test_erro_da_pagina_vira_indisponivel(status: int) -> None:
    fetcher = _fetcher_with(lambda request: httpx.Response(status, content=HTML))

    assert _failure(lambda: _page(fetcher)).category is FetchFailureCategory.HTTP_ERROR


@pytest.mark.parametrize(
    "error",
    [httpx.ReadTimeout("lento"), httpx.ConnectTimeout("lento"), httpx.PoolTimeout("lento")],
)
def test_tempo_esgotado_vira_indisponivel(error: Exception) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise error

    assert _failure(lambda: _page(_fetcher_with(handler))).category is (
        FetchFailureCategory.TIMEOUT
    )


def test_falha_de_conexao_vira_indisponivel() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("recusada")

    assert _failure(lambda: _page(_fetcher_with(handler))).category is (
        FetchFailureCategory.HTTP_ERROR
    )


def test_prazo_total_vale_entre_os_redirecionamentos() -> None:
    now = [0.0]

    def handler(request: httpx.Request) -> httpx.Response:
        now[0] += 1.0
        return httpx.Response(302, headers={"Location": "/outra"})

    fetcher = SafeFetcher(
        POLICY,
        transport_factory=lambda deadline: httpx.MockTransport(handler),
        clock=lambda: now[0],
    )

    failure = _failure(lambda: _page(fetcher))

    assert failure.category is FetchFailureCategory.TIMEOUT
    assert now[0] == 3.0


# --- Backend de rede: conferencia na abertura da conexao --------------------------------


class RecordingStream(httpcore.NetworkStream):
    def __init__(self, response: bytes, log: dict, clock_step: Callable[[], None] | None):
        self._chunks = [response]
        self._log = log
        self._clock_step = clock_step

    def read(self, max_bytes: int, timeout: float | None = None) -> bytes:
        self._log.setdefault("read_timeouts", []).append(timeout)
        if self._clock_step is not None:
            self._clock_step()
        return self._chunks.pop(0) if self._chunks else b""

    def write(self, buffer: bytes, timeout: float | None = None) -> None:
        self._log["sent"] = self._log.get("sent", b"") + buffer

    def close(self) -> None:
        pass

    def start_tls(self, ssl_context, server_hostname=None, timeout=None):
        self._log["sni"] = server_hostname
        return self

    def get_extra_info(self, info: str):
        return None


class RecordingBackend(httpcore.NetworkBackend):
    def __init__(self, response: bytes, clock_step: Callable[[], None] | None = None):
        self.connections: list[tuple[str, int]] = []
        self.log: dict = {}
        self._response = response
        self._clock_step = clock_step

    def connect_tcp(self, host, port, timeout=None, local_address=None, socket_options=None):
        self.connections.append((host, port))
        return RecordingStream(self._response, self.log, self._clock_step)


def _http_response(body: bytes = HTML.encode(), status: str = "200 OK", **headers: str) -> bytes:
    lines = [f"HTTP/1.1 {status}", f"Content-Length: {len(body)}", "Connection: close"]
    lines += [f"{name.replace('_', '-')}: {value}" for name, value in headers.items()]
    return ("\r\n".join(lines) + "\r\n\r\n").encode() + body


def _stack_fetcher(
    resolver: Callable[[str, int], list[str]],
    inner: httpcore.NetworkBackend,
    clock: Callable[[], float] = time.monotonic,
) -> SafeFetcher:
    return SafeFetcher(
        POLICY,
        transport_factory=lambda deadline: SafeHTTPTransport(
            SafeNetworkBackend(
                POLICY, deadline=deadline, resolver=resolver, inner=inner, clock=clock
            )
        ),
        clock=clock,
    )


def test_conecta_ao_endereco_conferido_com_o_nome_no_host_e_no_sni() -> None:
    lookups: list[str] = []
    inner = RecordingBackend(_http_response(Content_Type="text/html"))

    def resolver(host: str, port: int) -> list[str]:
        lookups.append(host)
        return [PUBLIC_IP]

    page = _page(_stack_fetcher(resolver, inner), "https://www.example.com/artigo")

    assert page.metadata.title == "Titulo"
    assert lookups == ["www.example.com"]
    assert inner.connections == [(PUBLIC_IP, 443)]
    assert inner.log["sni"] == "www.example.com"
    sent = inner.log["sent"].decode()
    assert "Host: www.example.com\r\n" in sent
    assert "Cookie" not in sent and "Authorization" not in sent and "Referer" not in sent


def test_nome_que_resolve_para_endereco_interno_nao_conecta() -> None:
    inner = RecordingBackend(_http_response(Content_Type="text/html"))
    fetcher = _stack_fetcher(lambda host, port: [PUBLIC_IP, "10.0.0.7"], inner)

    failure = _failure(lambda: _page(fetcher, "https://misto.example.com/"))

    assert failure.category is FetchFailureCategory.BLOCKED
    assert failure.block_reason is BlockReason.PRIVATE_ADDRESS
    assert inner.connections == []


def test_redirecionamento_para_nome_interno_nao_conecta() -> None:
    inner = RecordingBackend(
        _http_response(b"", "302 Found", Location="http://interno.example.com/admin")
    )
    answers = {"encurtador.example": [PUBLIC_IP], "interno.example.com": ["192.168.0.10"]}
    fetcher = _stack_fetcher(lambda host, port: answers[host], inner)

    failure = _failure(lambda: _page(fetcher, "http://encurtador.example/abc"))

    assert failure.category is FetchFailureCategory.BLOCKED
    assert failure.redirects == 1
    assert inner.connections == [(PUBLIC_IP, 80)]


def test_resolucao_lenta_vira_tempo_esgotado() -> None:
    inner = RecordingBackend(_http_response())

    def slow(host: str, port: int) -> list[str]:
        time.sleep(0.5)
        return [PUBLIC_IP]

    fetcher = _stack_fetcher(slow, inner)
    started = time.monotonic()
    failure = _failure(
        lambda: _page(fetcher, "https://lento.example.com/", page_timeout_seconds=0.1)
    )

    assert failure.category is FetchFailureCategory.TIMEOUT
    assert time.monotonic() - started < 0.45
    assert inner.connections == []


def test_leitura_lenta_passa_do_prazo_total() -> None:
    now = [0.0]

    def step() -> None:
        now[0] += 3.0

    inner = RecordingBackend(_http_response(Content_Type="text/html"), clock_step=step)
    fetcher = _stack_fetcher(lambda host, port: [PUBLIC_IP], inner, clock=lambda: now[0])

    failure = _failure(lambda: _page(fetcher, "https://www.example.com/"))

    assert failure.category is FetchFailureCategory.TIMEOUT
    assert all(t is not None and t <= 2.5 for t in inner.log["read_timeouts"])


# --- Revisao da SPEC-032: resposta comprimida -----------------------------------------


@pytest.mark.parametrize("encoding", ["gzip", "deflate", "br"])
def test_pede_sem_compressao_e_recusa_resposta_comprimida(encoding: str) -> None:
    # Bomba de descompressao: 64 KiB de gzip viravam dezenas de MB antes do limite.
    import gzip

    seen: list[httpx.Request] = []
    bomb = gzip.compress(b"\0" * (SETTINGS.image_max_bytes * 4))

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(
            200,
            headers={"Content-Type": "image/png", "Content-Encoding": encoding},
            content=bomb,
        )

    fetcher = _fetcher_with(handler)
    failure = _failure(
        lambda: SafeImageFetcher(fetcher, SETTINGS).fetch_image("https://img.example.com/a.png")
    )

    assert failure.category is FetchFailureCategory.HTTP_ERROR
    assert seen[0].headers["Accept-Encoding"] == "identity"
