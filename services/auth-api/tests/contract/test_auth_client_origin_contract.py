"""Origem real no limite do login e na auditoria (SPEC-003, US2, T023, R8)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from auth_api.api.client_origin import parse_trusted_networks
from auth_api.domain.audit import AuditEventType
from auth_api.main import app

GATEWAY = "172.30.0.10"
LOGIN_URL = "/api/v1/auth/login"


def _login(client: TestClient, email: str, origem: str):
    return client.post(
        LOGIN_URL,
        json={"email": email, "password": "senha-errada", "deviceIdentifier": "d-1"},
        headers={"X-Forwarded-For": origem},
    )


@pytest.fixture
def gateway_confiavel():
    """`TRUSTED_PROXY_CIDRS` com o gateway; o `monkeypatch` apagaria o atributo do `State`."""

    anterior = app.state.trusted_proxy_networks
    app.state.trusted_proxy_networks = parse_trusted_networks([f"{GATEWAY}/32"])
    try:
        yield
    finally:
        app.state.trusted_proxy_networks = anterior


def test_Cenario1OrigensDistintasPeloGatewayContamSeparadas(
    auth_http_context, gateway_confiavel
) -> None:
    context = auth_http_context
    context.PasswordService.VerificationResult = False
    via_gateway = TestClient(app, client=(GATEWAY, 50000))
    limite = 5  # login: 5 em 60 segundos por origem e identidade (FR-011)

    primeira = [_login(via_gateway, context.User.email, "203.0.113.1") for _ in range(limite)]
    estourou = _login(via_gateway, context.User.email, "203.0.113.1")
    segunda = _login(via_gateway, context.User.email, "203.0.113.2")

    assert [response.status_code for response in primeira] == [401] * limite
    assert estourou.status_code == 429
    assert segunda.status_code == 401


def test_Cenario2CabecalhoForjadoSemProxyConfiavelEIgnorado(auth_http_context) -> None:
    context = auth_http_context
    context.PasswordService.VerificationResult = False
    direto = TestClient(app, client=("198.51.100.20", 50000))

    respostas = [
        _login(direto, context.User.email, f"203.0.113.{numero}") for numero in range(1, 7)
    ]

    # Trocar o cabecalho a cada tentativa nao foge do limite: a chave e a da conexao.
    assert [response.status_code for response in respostas] == [401] * 5 + [429]

    falhas = [
        event
        for event in context.AuditRepository.list_events()
        if event.event_type == AuditEventType.LOGIN_FAILED
    ]
    assert falhas
    assert {event.ip_address for event in falhas} == {"198.51.100.20"}
