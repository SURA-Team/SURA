"""Conferencia do destino da busca da previa de link (SPEC-032, T050; ADR-051, item 2).

Regra pura, sem rede: quem resolve o nome e a infraestrutura, que passa aqui cada
endereco obtido, na abertura da conexao (pesquisa, R6). O destino so e aceito com:

- esquema `http` ou `https`;
- porta 80 ou 443;
- servidor fora de `CHAT_LINK_PREVIEW_BLOCKED_HOSTS` e dos servidores das URLs-base da
  configuracao, com os subdominios;
- todos os enderecos globais: `is_global`, fora de `100.64.0.0/10`, sem *multicast*, e,
  no IPv6, tambem o IPv4 que ele carrega (`::ffff:a.b.c.d`, 6to4 e NAT64) conferido.

Os nomes de `CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS` (so em `local` e `test`, N14)
dispensam a conferencia do endereco e da porta, para o servidor local dos testes em porta
alta (decisao da Tech Lead, 2026-12-14): esquema e servidores do SURA continuam valendo.

O motivo do bloqueio (`BlockReason`) vai so para o log, nunca para a resposta (N5, R13).
"""

from __future__ import annotations

import ipaddress
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from urllib.parse import urlsplit

__all__ = [
    "ALLOWED_PORTS",
    "ALLOWED_SCHEMES",
    "BlockReason",
    "BlockedDestinationError",
    "OutboundPolicy",
    "is_allowed_ip",
]

ALLOWED_SCHEMES = frozenset({"http", "https"})
ALLOWED_PORTS = frozenset({80, 443})
DEFAULT_PORTS = {"http": 80, "https": 443}

_SHARED_ADDRESS_SPACE = ipaddress.ip_network("100.64.0.0/10")
# IPv4 dentro de IPv6 alem do `::ffff:a.b.c.d`: o compativel (obsoleto) e o NAT64.
_IPV4_COMPATIBLE = ipaddress.ip_network("::/96")
_NAT64_PREFIXES = (
    ipaddress.ip_network("64:ff9b::/96"),
    ipaddress.ip_network("64:ff9b:1::/48"),
)


class BlockReason(StrEnum):
    """Categoria do bloqueio, so para o log (pesquisa, R13)."""

    PRIVATE_ADDRESS = "privateAddress"
    SURA_HOST = "suraHost"
    SCHEME = "scheme"
    PORT = "port"


class BlockedDestinationError(Exception):
    """O destino nao pode ser buscado. A mensagem e so a categoria, sem o endereco."""

    def __init__(self, reason: BlockReason) -> None:
        super().__init__(reason.value)
        self.reason = reason


def _normalize_host(host: str) -> str:
    return host.strip().lower().rstrip(".")


def _matches(host: str, names: Iterable[str]) -> bool:
    """O nome e um dos `names` ou subdominio de um deles."""

    return any(host == name or host.endswith(f".{name}") for name in names)


def _parse_ip(value: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    candidate = value.strip()
    if candidate.startswith("[") and candidate.endswith("]"):
        candidate = candidate[1:-1]
    # O indice de zona (`fe80::1%eth0`) nao muda a conferencia do endereco.
    candidate = candidate.split("%", 1)[0]
    try:
        return ipaddress.ip_address(candidate)
    except ValueError:
        return None


def _is_allowed_ipv4(address: ipaddress.IPv4Address) -> bool:
    return (
        address.is_global
        and not address.is_multicast
        and address not in _SHARED_ADDRESS_SPACE
    )


def is_allowed_ip(address: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    """Endereco global, fora de `100.64.0.0/10` e sem *multicast* (pesquisa, R6)."""

    if isinstance(address, ipaddress.IPv4Address):
        return _is_allowed_ipv4(address)
    embedded = _embedded_ipv4(address)
    if embedded is not None:
        return _is_allowed_ipv4(embedded) and address not in _IPV4_COMPATIBLE
    return address.is_global and not address.is_multicast


def _embedded_ipv4(address: ipaddress.IPv6Address) -> ipaddress.IPv4Address | None:
    """O IPv4 que o IPv6 carrega, quando carrega um."""

    if address.ipv4_mapped is not None:
        return address.ipv4_mapped
    if address.sixtofour is not None:
        return address.sixtofour
    if address in _IPV4_COMPATIBLE:
        return ipaddress.IPv4Address(int(address) & 0xFFFFFFFF)
    if any(address in prefix for prefix in _NAT64_PREFIXES):
        return ipaddress.IPv4Address(int(address) & 0xFFFFFFFF)
    return None


@dataclass(frozen=True, slots=True)
class OutboundPolicy:
    """O que a busca da previa pode alcancar.

    `blocked_hosts` e `test_allowed_hosts` ficam em minusculas, sem o ponto final, e
    valem tambem para os subdominios.
    """

    blocked_hosts: tuple[str, ...] = ()
    test_allowed_hosts: tuple[str, ...] = ()

    @classmethod
    def build(
        cls,
        *,
        blocked_hosts: Iterable[str] = (),
        internal_base_urls: Iterable[str] = (),
        test_allowed_hosts: Iterable[str] = (),
    ) -> OutboundPolicy:
        """Junta os dominios bloqueados com os servidores das URLs-base da configuracao."""

        names: list[str] = [_normalize_host(name) for name in blocked_hosts]
        for base_url in internal_base_urls:
            host = urlsplit(base_url.strip()).hostname if base_url.strip() else None
            if host:
                names.append(_normalize_host(host))
        allowed = (_normalize_host(name) for name in test_allowed_hosts)
        return cls(
            blocked_hosts=tuple(dict.fromkeys(name for name in names if name)),
            test_allowed_hosts=tuple(dict.fromkeys(name for name in allowed if name)),
        )

    def is_test_allowed(self, host: str) -> bool:
        return _matches(_normalize_host(host), self.test_allowed_hosts)

    def check_destination(self, scheme: str, host: str, port: int | None) -> None:
        """Confere esquema, porta, servidores do SURA e o endereco literal, sem resolver.

        `port` vazio e a porta padrao do esquema. O nome que nao e um endereco literal
        passa aqui e e conferido de novo, endereco a endereco, por `check_resolved`.
        """

        normalized_scheme = scheme.strip().lower()
        if normalized_scheme not in ALLOWED_SCHEMES:
            raise BlockedDestinationError(BlockReason.SCHEME)
        normalized_host = _normalize_host(host)
        if not normalized_host:
            raise BlockedDestinationError(BlockReason.SCHEME)
        if _matches(normalized_host, self.blocked_hosts):
            raise BlockedDestinationError(BlockReason.SURA_HOST)
        if self.is_test_allowed(normalized_host):
            # O servidor local dos testes de integracao usa porta alta (decisao da Tech
            # Lead, 2026-12-14): o nome liberado dispensa a porta e o endereco.
            return
        effective_port = DEFAULT_PORTS[normalized_scheme] if port is None else port
        if effective_port not in ALLOWED_PORTS:
            raise BlockedDestinationError(BlockReason.PORT)
        literal = _parse_ip(normalized_host)
        if literal is not None and not is_allowed_ip(literal):
            raise BlockedDestinationError(BlockReason.PRIVATE_ADDRESS)

    def check_url(self, url: str) -> None:
        """`check_destination` a partir do endereco inteiro.

        O endereco que nao se le (sem servidor ou com porta invalida) e recusado como
        esquema invalido.
        """

        try:
            parts = urlsplit(url.strip())
            port = parts.port
        except ValueError as exc:
            raise BlockedDestinationError(BlockReason.SCHEME) from exc
        self.check_destination(parts.scheme, parts.hostname or "", port)

    def check_resolved(self, host: str, addresses: Sequence[str]) -> None:
        """Confere todos os enderecos que o nome resolveu; um so bloqueado barra a busca."""

        if self.is_test_allowed(host):
            return
        if not addresses:
            raise BlockedDestinationError(BlockReason.PRIVATE_ADDRESS)
        for value in addresses:
            address = _parse_ip(value)
            if address is None or not is_allowed_ip(address):
                raise BlockedDestinationError(BlockReason.PRIVATE_ADDRESS)
