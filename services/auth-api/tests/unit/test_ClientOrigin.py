"""Origem real atras do gateway (SPEC-003, US2, T022, R8)."""

from __future__ import annotations

import pytest

from auth_api.api.client_origin import parse_trusted_networks, resolve_client_ip

GATEWAY = "172.30.0.10"
REDES = parse_trusted_networks(["172.30.0.10/32", "10.0.0.0/8"])


def test_ProxyConfiavelComUmSaltoDevolveOCliente() -> None:
    assert resolve_client_ip(GATEWAY, "203.0.113.7", REDES) == "203.0.113.7"


def test_VariosSaltosDevolveOMaisADireitaQueNaoEConfiavel() -> None:
    # O cliente escreveu 1.2.3.4; o primeiro salto confiavel anotou 203.0.113.7.
    cabecalho = "1.2.3.4, 203.0.113.7, 10.1.2.3"

    assert resolve_client_ip(GATEWAY, cabecalho, REDES) == "203.0.113.7"


def test_ConexaoNaoConfiavelIgnoraOCabecalho() -> None:
    assert resolve_client_ip("198.51.100.20", "203.0.113.7", REDES) == "198.51.100.20"


@pytest.mark.parametrize("cabecalho", [None, "", "nao-e-ip", "203.0.113.7, lixo", " , "])
def test_SemCabecalhoOuMalformadoValeAConexao(cabecalho: str | None) -> None:
    assert resolve_client_ip(GATEWAY, cabecalho, REDES) == GATEWAY


def test_IPv6() -> None:
    redes = parse_trusted_networks(["fd00::/8"])

    assert resolve_client_ip("fd00::10", "2001:db8:0:0::1", redes) == "2001:db8::1"
    assert resolve_client_ip("2001:db8::5", "2001:db8::1", redes) == "2001:db8::5"


def test_SemRedesConfiaveisNuncaLeOCabecalho() -> None:
    assert resolve_client_ip(GATEWAY, "203.0.113.7", ()) == GATEWAY


def test_TodosOsSaltosConfiaveisDevolveOMaisAEsquerda() -> None:
    assert resolve_client_ip(GATEWAY, "10.0.0.1, 10.0.0.2", REDES) == "10.0.0.1"


@pytest.mark.parametrize("peer", [None, ""])
def test_ConexaoSemEnderecoDevolveUnknown(peer: str | None) -> None:
    assert resolve_client_ip(peer, "203.0.113.7", REDES) == "unknown"


def test_ConexaoQueNaoEIpValeComoVeio() -> None:
    # O TestClient conecta como "testclient": nunca e rede confiavel.
    assert resolve_client_ip("testclient", "203.0.113.7", REDES) == "testclient"
