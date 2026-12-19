"""*Backend* de rede do `httpcore` que confere o endereco na abertura da conexao.

SPEC-032, T053; ADR-051, item 2; pesquisa R6. O `httpcore` (que o `httpx` usa) pede a
conexao com o nome do servidor. Aqui o nome e resolvido uma unica vez, **todos** os
enderecos obtidos passam pela conferencia do dominio (`OutboundPolicy.check_resolved`) e
a conexao vai a um desses enderecos ja conferidos, sem segunda resolucao. O nome original
continua no `Host` (montado pelo `httpx`) e no SNI do TLS (o `httpcore` usa o nome da
origem no `start_tls`). Um nome que resolve para um endereco publico numa consulta e para
um interno na seguinte (*DNS rebinding*) nao passa, porque so ha uma consulta.

O mesmo *backend* limita o tempo total da busca: a resolucao, a conexao, o TLS e cada
leitura e escrita usam no maximo o que falta ate o prazo.
"""

from __future__ import annotations

import ipaddress
import socket
import ssl
import time
import typing
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeoutError

import httpcore

from chat_api.domain.outbound_address import (
    BlockedDestinationError,
    BlockReason,
    OutboundPolicy,
)

Resolver = Callable[[str, int], Sequence[str]]
Clock = Callable[[], float]

# Poucas resolucoes ao mesmo tempo: o limite de pedidos por colaborador ja segura o volume.
_RESOLVER_POOL = ThreadPoolExecutor(max_workers=8, thread_name_prefix="previa-dns")


def resolve_with_system(host: str, port: int) -> list[str]:
    """Enderecos IPv4 e IPv6 do nome, pela resolucao do sistema."""

    results = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    return list(dict.fromkeys(str(sockaddr[0]) for *_, sockaddr in results))


def _remaining(deadline: float | None, clock: Clock) -> float | None:
    if deadline is None:
        return None
    return deadline - clock()


def _bounded_timeout(
    timeout: float | None,
    deadline: float | None,
    clock: Clock,
    error: type[httpcore.TimeoutException],
) -> float | None:
    remaining = _remaining(deadline, clock)
    if remaining is None:
        return timeout
    if remaining <= 0:
        raise error("Prazo da busca esgotado.")
    return remaining if timeout is None else min(timeout, remaining)


class DeadlineStream(httpcore.NetworkStream):
    """Conexao que nunca espera alem do prazo total da busca."""

    def __init__(self, inner: httpcore.NetworkStream, deadline: float | None, clock: Clock):
        self._inner = inner
        self._deadline = deadline
        self._clock = clock

    def read(self, max_bytes: int, timeout: float | None = None) -> bytes:
        bounded = _bounded_timeout(timeout, self._deadline, self._clock, httpcore.ReadTimeout)
        return self._inner.read(max_bytes, bounded)

    def write(self, buffer: bytes, timeout: float | None = None) -> None:
        bounded = _bounded_timeout(timeout, self._deadline, self._clock, httpcore.WriteTimeout)
        self._inner.write(buffer, bounded)

    def close(self) -> None:
        self._inner.close()

    def start_tls(
        self,
        ssl_context: ssl.SSLContext,
        server_hostname: str | None = None,
        timeout: float | None = None,
    ) -> httpcore.NetworkStream:
        bounded = _bounded_timeout(
            timeout, self._deadline, self._clock, httpcore.ConnectTimeout
        )
        stream = self._inner.start_tls(ssl_context, server_hostname, bounded)
        return DeadlineStream(stream, self._deadline, self._clock)

    def get_extra_info(self, info: str) -> typing.Any:
        return self._inner.get_extra_info(info)


class SafeNetworkBackend(httpcore.NetworkBackend):
    """Resolve, confere e conecta ao endereco conferido (pesquisa, R6)."""

    def __init__(
        self,
        policy: OutboundPolicy,
        *,
        deadline: float | None = None,
        resolver: Resolver | None = None,
        inner: httpcore.NetworkBackend | None = None,
        clock: Clock = time.monotonic,
    ) -> None:
        self._policy = policy
        self._deadline = deadline
        self._resolver = resolver or resolve_with_system
        self._inner = inner or httpcore.SyncBackend()
        self._clock = clock

    def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options: typing.Iterable[httpcore.SOCKET_OPTION] | None = None,
    ) -> httpcore.NetworkStream:
        # Porta, servidores do SURA e endereco literal, de novo, na conexao.
        self._policy.check_destination("http", host, port)
        addresses = self._addresses_for(host, port)
        self._policy.check_resolved(host, addresses)

        last_error: Exception | None = None
        for address in addresses:
            bounded = _bounded_timeout(
                timeout, self._deadline, self._clock, httpcore.ConnectTimeout
            )
            try:
                stream = self._inner.connect_tcp(
                    address,
                    port,
                    timeout=bounded,
                    local_address=local_address,
                    socket_options=socket_options,
                )
            except httpcore.ConnectError as exc:
                last_error = exc
                continue
            return DeadlineStream(stream, self._deadline, self._clock)
        raise httpcore.ConnectError("Nenhum endereco conferido aceitou a conexao.") from (
            last_error
        )

    def connect_unix_socket(
        self,
        path: str,
        timeout: float | None = None,
        socket_options: typing.Iterable[httpcore.SOCKET_OPTION] | None = None,
    ) -> httpcore.NetworkStream:
        raise BlockedDestinationError(BlockReason.SCHEME)

    def sleep(self, seconds: float) -> None:
        self._inner.sleep(seconds)

    def _addresses_for(self, host: str, port: int) -> list[str]:
        literal = host[1:-1] if host.startswith("[") and host.endswith("]") else host
        try:
            return [str(ipaddress.ip_address(literal))]
        except ValueError:
            pass

        remaining = _bounded_timeout(None, self._deadline, self._clock, httpcore.ConnectTimeout)
        future = _RESOLVER_POOL.submit(self._resolver, host, port)
        try:
            resolved = future.result(timeout=remaining)
        except FutureTimeoutError as exc:
            raise httpcore.ConnectTimeout("Prazo da resolucao do nome esgotado.") from exc
        except OSError as exc:
            raise httpcore.ConnectError("O nome nao foi resolvido.") from exc
        return list(dict.fromkeys(resolved))
