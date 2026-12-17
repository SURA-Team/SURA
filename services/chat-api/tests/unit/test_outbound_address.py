"""Conferencia do destino da busca da previa (SPEC-032, T031; cenarios 2.3 e 2.5, SC-004).

Sem rede: os enderecos resolvidos sao passados direto a `check_resolved`.
"""

from __future__ import annotations

import pytest

from chat_api.domain.outbound_address import (
    BlockedDestinationError,
    BlockReason,
    OutboundPolicy,
)
from chat_api.infrastructure.link_preview.safe_fetcher import (
    outbound_policy_from_settings,
)
from chat_api.settings import load_chat_settings

POLICY = OutboundPolicy.build(
    blocked_hosts=("sura.example.com", "gateway.example.net"),
    internal_base_urls=(
        "http://auth-api:8000/api/v1",
        "https://users.interno.example.org/api/v1",
        "",
    ),
)

BLOCKED_ADDRESSES = [
    "10.0.0.1",
    "10.255.255.255",
    "172.16.0.1",
    "172.31.255.254",
    "192.168.1.1",
    "127.0.0.1",
    "127.10.0.1",
    "0.0.0.0",
    "169.254.169.254",
    "100.64.0.1",
    "100.127.255.254",
    "224.0.0.1",
    "239.255.255.250",
    "255.255.255.255",
    "::1",
    "::",
    "fc00::1",
    "fd12:3456::1",
    "fe80::1",
    "::ffff:10.0.0.1",
    "::ffff:127.0.0.1",
    "::ffff:169.254.169.254",
    "::7f00:1",
    "2002:7f00:1::1",
    "64:ff9b::a00:1",
    "ff02::1",
]


def _reason(callable_, *args) -> BlockReason:
    with pytest.raises(BlockedDestinationError) as caught:
        callable_(*args)
    return caught.value.reason


@pytest.mark.parametrize("address", BLOCKED_ADDRESSES)
def test_recusa_endereco_literal_interno(address: str) -> None:
    host = f"[{address}]" if ":" in address else address
    assert _reason(POLICY.check_url, f"https://{host}/pagina") is BlockReason.PRIVATE_ADDRESS


@pytest.mark.parametrize("address", BLOCKED_ADDRESSES)
def test_recusa_nome_que_resolve_para_endereco_interno(address: str) -> None:
    assert (
        _reason(POLICY.check_resolved, "pagina.example.com", [address])
        is BlockReason.PRIVATE_ADDRESS
    )


def test_recusa_nome_que_resolve_para_um_publico_e_um_privado() -> None:
    assert (
        _reason(POLICY.check_resolved, "misto.example.com", ["93.184.216.34", "10.0.0.5"])
        is BlockReason.PRIVATE_ADDRESS
    )
    assert (
        _reason(
            POLICY.check_resolved,
            "misto.example.com",
            ["2606:2800:220:1:248:1893:25c8:1946", "::ffff:192.168.0.1"],
        )
        is BlockReason.PRIVATE_ADDRESS
    )


def test_recusa_nome_sem_endereco() -> None:
    assert _reason(POLICY.check_resolved, "vazio.example.com", []) is BlockReason.PRIVATE_ADDRESS


def test_aceita_endereco_global() -> None:
    POLICY.check_url("https://93.184.216.34/")
    POLICY.check_url("http://[2606:2800:220:1:248:1893:25c8:1946]/")
    POLICY.check_url("https://www.example.com/artigo?id=1")
    POLICY.check_resolved(
        "www.example.com", ["93.184.216.34", "2606:2800:220:1:248:1893:25c8:1946"]
    )
    POLICY.check_resolved("www.example.com", ["::ffff:93.184.216.34"])


@pytest.mark.parametrize(
    "url", ["https://example.com:8443/", "http://example.com:8080/", "http://example.com:22/"]
)
def test_recusa_porta_diferente_de_80_e_443(url: str) -> None:
    assert _reason(POLICY.check_url, url) is BlockReason.PORT


def test_aceita_portas_80_e_443_explicitas_ou_padrao() -> None:
    for url in (
        "http://example.com/",
        "https://example.com/",
        "http://example.com:80/",
        "https://example.com:443/",
        "http://example.com:443/",
    ):
        POLICY.check_url(url)


@pytest.mark.parametrize(
    "url",
    [
        "ftp://example.com/arquivo",
        "file:///etc/passwd",
        "gopher://example.com/",
        "javascript:alert(1)",
        "data:text/html,oi",
        "https:///sem-servidor",
        "https://example.com:porta/",
    ],
)
def test_recusa_esquema_diferente_de_http_e_https(url: str) -> None:
    assert _reason(POLICY.check_url, url) is BlockReason.SCHEME


@pytest.mark.parametrize(
    "url",
    [
        "https://sura.example.com/",
        "https://SURA.example.com./",
        "https://api.sura.example.com/",
        "https://a.b.gateway.example.net/x",
        "http://auth-api/api/v1/me",
        "https://users.interno.example.org/",
        "https://x.users.interno.example.org/",
    ],
)
def test_recusa_servidores_do_sura_com_subdominios(url: str) -> None:
    assert _reason(POLICY.check_url, url) is BlockReason.SURA_HOST


def test_nao_confunde_sufixo_sem_ponto_com_subdominio() -> None:
    POLICY.check_url("https://naosura.example.com/")
    POLICY.check_url("https://sura.example.com.evil.example/")


def test_servidores_das_urls_base_da_configuracao_sao_bloqueados() -> None:
    settings = load_chat_settings(
        {
            "AUTH_API_BASE_URL": "http://auth-api.sura.internal:8000/api/v1",
            "USERS_API_BASE_URL": "http://users-api:8020/api/v1",
            "ORG_API_BASE_URL": "http://org-api:8010/api/v1",
            "FILES_API_BASE_URL": "http://files-api:8030/api/v1",
            "CHAT_REALTIME_PUBLIC_URL": "wss://chat.sura.example.com/api/v1/chat/realtime",
            "CHAT_LINK_PREVIEW_BLOCKED_HOSTS": "sura.example.com",
        }
    )
    policy = outbound_policy_from_settings(settings)

    for host in (
        "auth-api.sura.internal",
        "users-api",
        "org-api",
        "files-api",
        "chat.sura.example.com",
        "app.sura.example.com",
    ):
        assert _reason(policy.check_url, f"https://{host}/") is BlockReason.SURA_HOST


def test_nome_liberado_para_teste_dispensa_o_endereco_e_a_porta() -> None:
    policy = OutboundPolicy.build(
        blocked_hosts=("sura.example.com",),
        test_allowed_hosts=("pagina-de-teste", "127.0.0.1"),
    )

    policy.check_url("http://pagina-de-teste/")
    policy.check_url("http://sub.pagina-de-teste/")
    policy.check_url("http://127.0.0.1/")
    policy.check_resolved("pagina-de-teste", ["127.0.0.1"])
    # O servidor local dos testes usa porta alta (decisao da Tech Lead, 2026-12-14).
    policy.check_url("http://pagina-de-teste:8080/")
    policy.check_url("http://127.0.0.1:54321/")
    assert _reason(policy.check_url, "http://outro-nome:8080/") is BlockReason.PORT
    assert _reason(policy.check_url, "http://10.0.0.1:8080/") is BlockReason.PORT
    assert _reason(policy.check_url, "ftp://pagina-de-teste/") is BlockReason.SCHEME
    assert _reason(policy.check_url, "http://app.sura.example.com:8080/") is BlockReason.SURA_HOST
    assert (
        _reason(policy.check_resolved, "outro-nome", ["127.0.0.1"])
        is BlockReason.PRIVATE_ADDRESS
    )


def test_motivo_do_bloqueio_nao_leva_o_endereco() -> None:
    with pytest.raises(BlockedDestinationError) as caught:
        POLICY.check_url("https://10.1.2.3/segredo?token=abc")

    assert str(caught.value) == "privateAddress"
