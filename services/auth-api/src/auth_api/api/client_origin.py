"""Origem real da requisicao atras do gateway, sem aceitar cabecalho forjado (SPEC-003, R8).

O `X-Forwarded-For` so e lido quando quem conectou esta numa rede confiavel
(`TRUSTED_PROXY_CIDRS`). A origem e o endereco mais a direita da lista que nao e de
proxy confiavel: e o unico escrito por um salto confiavel. Nos demais casos vale o
endereco da conexao.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from ipaddress import (
    IPv4Address,
    IPv4Network,
    IPv6Address,
    IPv6Network,
    ip_address,
    ip_network,
)

UNKNOWN_CLIENT_IP = "unknown"
# Atributo de `request.state` com a origem resolvida pelo middleware de `main.py`.
CLIENT_ORIGIN_STATE = "client_origin"

TrustedNetwork = IPv4Network | IPv6Network


def parse_trusted_networks(cidrs: Iterable[str]) -> tuple[TrustedNetwork, ...]:
    """Converte as redes de `TRUSTED_PROXY_CIDRS`, ja validadas na carga das configuracoes."""

    return tuple(ip_network(cidr, strict=True) for cidr in cidrs)


def resolve_client_ip(
    peer: str | None,
    x_forwarded_for: str | None,
    trusted_networks: Sequence[TrustedNetwork],
) -> str:
    """Devolve a origem da requisicao; sem endereco nenhum, `unknown`, que segue limitado."""

    if not peer:
        return UNKNOWN_CLIENT_IP

    peer_ip = _parse_ip(peer)

    if peer_ip is None:
        return peer

    peer_text = str(peer_ip)

    if not x_forwarded_for or not _is_trusted(peer_ip, trusted_networks):
        return peer_text

    hops: list[IPv4Address | IPv6Address] = []

    for raw_hop in x_forwarded_for.split(","):
        hop = _parse_ip(raw_hop.strip())

        # Cabecalho malformado nao e confiavel por inteiro: vale a conexao.
        if hop is None:
            return peer_text

        hops.append(hop)

    for hop in reversed(hops):
        if not _is_trusted(hop, trusted_networks):
            return str(hop)

    # Todos os saltos sao proxies confiaveis: o mais a esquerda e o mais distante conhecido.
    return str(hops[0])


def _parse_ip(value: str) -> IPv4Address | IPv6Address | None:
    try:
        return ip_address(value)
    except ValueError:
        return None


def _is_trusted(
    address: IPv4Address | IPv6Address,
    trusted_networks: Sequence[TrustedNetwork],
) -> bool:
    return any(address in network for network in trusted_networks)
