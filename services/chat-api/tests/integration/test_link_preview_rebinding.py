"""*DNS rebinding* na busca da previa (SPEC-032, T041; cenario 2.3, SC-004; pesquisa R6).

Um resolvedor de teste devolve um endereco publico na primeira consulta e `127.0.0.1` na
segunda. A conferencia acontece na abertura da conexao, com uma unica resolucao, e a
conexao vai ao endereco conferido: nenhuma conexao chega ao endereco interno.

A rede de verdade fica fora: o *backend* interno do teste so registra o endereco a que a
busca tentaria conectar e recusa a conexao, sem sair para a internet. Um servidor local
em `127.0.0.1` confirma que nada chegou ao endereco interno.

Nao usa o banco: roda sem `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import threading
import typing
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpcore
import pytest

from chat_api.domain.link_preview import FetchFailureCategory, LinkFetchError
from chat_api.domain.outbound_address import BlockReason, OutboundPolicy
from chat_api.infrastructure.link_preview.safe_fetcher import (
    SafeFetcher,
    SafeHTTPTransport,
    SafePageFetcher,
)
from chat_api.infrastructure.link_preview.safe_network_backend import SafeNetworkBackend
from chat_api.settings import LinkPreviewSettings

PUBLIC_ADDRESS = "93.184.216.34"
HOST = "rebinding.exemplo.com"


class _AlternatingResolver:
    """Publico na primeira consulta, interno nas seguintes."""

    def __init__(self) -> None:
        self.calls = 0

    def __call__(self, host: str, port: int) -> list[str]:
        self.calls += 1
        return [PUBLIC_ADDRESS] if self.calls == 1 else ["127.0.0.1"]


class _RecordingBackend(httpcore.NetworkBackend):
    """Registra os enderecos pedidos e recusa a conexao: nada sai da maquina."""

    def __init__(self) -> None:
        self.addresses: list[str] = []

    def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options: typing.Iterable[httpcore.SOCKET_OPTION] | None = None,
    ) -> httpcore.NetworkStream:
        self.addresses.append(host)
        raise httpcore.ConnectError("conexao recusada no teste")

    def connect_unix_socket(
        self,
        path: str,
        timeout: float | None = None,
        socket_options: typing.Iterable[httpcore.SOCKET_OPTION] | None = None,
    ) -> httpcore.NetworkStream:
        raise httpcore.ConnectError("sem socket unix no teste")

    def sleep(self, seconds: float) -> None:
        return


class _Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self) -> None:
        super().__init__(("127.0.0.1", 0), _Handler)
        self.hits = 0


class _Handler(BaseHTTPRequestHandler):
    server: _Server

    def log_message(self, format: str, *args: object) -> None:
        return

    def do_GET(self) -> None:
        self.server.hits += 1
        self.send_response(200)
        self.end_headers()


@pytest.fixture
def internal_server() -> Iterator[_Server]:
    instance = _Server()
    thread = threading.Thread(target=instance.serve_forever, daemon=True)
    thread.start()
    try:
        yield instance
    finally:
        instance.shutdown()
        instance.server_close()


def _fetcher(
    resolver: _AlternatingResolver, backend: httpcore.NetworkBackend
) -> SafePageFetcher:
    policy = OutboundPolicy.build()
    fetcher = SafeFetcher(
        policy,
        transport_factory=lambda deadline: SafeHTTPTransport(
            SafeNetworkBackend(policy, deadline=deadline, resolver=resolver, inner=backend)
        ),
    )
    return SafePageFetcher(fetcher, LinkPreviewSettings())


def test_conexao_vai_ao_endereco_conferido_e_nunca_ao_interno(
    internal_server: _Server,
) -> None:
    resolver = _AlternatingResolver()
    backend = _RecordingBackend()
    fetcher = _fetcher(resolver, backend)

    with pytest.raises(LinkFetchError) as first:
        fetcher.fetch_page(f"http://{HOST}/")
    with pytest.raises(LinkFetchError) as second:
        fetcher.fetch_page(f"http://{HOST}/")

    # Primeira busca: uma so resolucao, publica, e a conexao vai a ela (recusada no teste).
    assert first.value.category is FetchFailureCategory.HTTP_ERROR
    # Segunda busca: o nome agora resolve para o interno e e barrado antes de conectar.
    assert second.value.category is FetchFailureCategory.BLOCKED
    assert second.value.block_reason is BlockReason.PRIVATE_ADDRESS
    assert resolver.calls == 2
    assert backend.addresses == [PUBLIC_ADDRESS]
    assert internal_server.hits == 0


def test_nome_que_resolve_para_publico_e_interno_ao_mesmo_tempo_nao_conecta() -> None:
    backend = _RecordingBackend()

    def mixed(host: str, port: int) -> list[str]:
        return [PUBLIC_ADDRESS, "127.0.0.1"]

    policy = OutboundPolicy.build()
    fetcher = SafePageFetcher(
        SafeFetcher(
            policy,
            transport_factory=lambda deadline: SafeHTTPTransport(
                SafeNetworkBackend(policy, deadline=deadline, resolver=mixed, inner=backend)
            ),
        ),
        LinkPreviewSettings(),
    )

    with pytest.raises(LinkFetchError) as caught:
        fetcher.fetch_page(f"https://{HOST}/")

    assert caught.value.category is FetchFailureCategory.BLOCKED
    assert backend.addresses == []
