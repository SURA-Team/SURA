"""Identidade das operacoes publicas (SPEC-040, T021; D2, ADR-019 e ADR-026).

As operacoes publicas exigem so a autenticacao: sem token ou com token recusado, 401
`AUTH_ACCESS_TOKEN_FAILED`; com a senha temporaria, 403 `AUTH_PASSWORD_CHANGE_REQUIRED`;
com a Auth API fora, 503 `SERVICE_UNAVAILABLE`. Testado com uma rota de apoio, ate as
rotas da central e do aparelho existirem: cada teste de contrato delas (T038, T060, T062
e T064) repete estes casos.
"""

from __future__ import annotations

import base64
from collections.abc import Callable
from typing import Annotated, Any

import httpx
import pytest
from fastapi import APIRouter, Depends
from fastapi.testclient import TestClient
from stubs import FakeIdentity, user_token

from notifications_api.api.dependencies import get_current_user_id, get_identity
from notifications_api.application.ports.identity import (
    AccessTokenRejectedError,
    IdentityUnavailableError,
    PasswordChangeRequiredError,
)
from notifications_api.infrastructure.clients.auth_api_identity import (
    PERMISSIONS_PATH,
    AuthApiIdentity,
)
from notifications_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from notifications_api.main import create_app

SUPPORT_PATH = "/api/v1/apoio/quem-sou"


def _client(identity: FakeIdentity) -> TestClient:
    router = APIRouter()

    @router.get(SUPPORT_PATH)
    def who_am_i(user_id: Annotated[str, Depends(get_current_user_id)]) -> dict[str, str]:
        return {"userId": user_id}

    app = create_app()
    app.include_router(router)
    app.dependency_overrides[get_identity] = lambda: identity
    return TestClient(app)


def test_token_valido_devolve_o_usuario_sem_exigir_permissao() -> None:
    response = _client(FakeIdentity()).get(SUPPORT_PATH, headers=user_token("user-1"))

    assert response.status_code == 200
    assert response.json() == {"userId": "user-1"}


@pytest.mark.parametrize(
    "headers",
    [{}, {"Authorization": "Basic abc"}, {"Authorization": "Bearer "}],
    ids=["sem-cabecalho", "outro-esquema", "token-vazio"],
)
def test_sem_token_e_401_sem_chamar_a_auth_api(headers: dict[str, str]) -> None:
    identity = FakeIdentity()

    response = _client(identity).get(SUPPORT_PATH, headers=headers)

    assert response.status_code == 401
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"
    assert body["error"]["message"] == "Sessão inválida ou expirada."
    assert identity.calls == []


def test_token_recusado_e_401() -> None:
    response = _client(FakeIdentity()).get(SUPPORT_PATH, headers=user_token("recusado"))

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_senha_temporaria_e_403() -> None:
    response = _client(FakeIdentity()).get(SUPPORT_PATH, headers=user_token("senha-temporaria"))

    assert response.status_code == 403
    error = response.json()["error"]
    assert error["code"] == "AUTH_PASSWORD_CHANGE_REQUIRED"
    assert error["message"] == "Troque a senha temporária para continuar."


def test_auth_api_fora_e_503() -> None:
    response = _client(FakeIdentity(down=True)).get(SUPPORT_PATH, headers=user_token("user-1"))

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


# Cliente real da Auth API


def _jwt(claims: str) -> str:
    payload = base64.urlsafe_b64encode(claims.encode()).rstrip(b"=").decode()
    return f"eyJhbGciOiJSUzI1NiJ9.{payload}.assinatura"


def _identity(handler: Callable[[httpx.Request], httpx.Response], **kwargs: Any) -> AuthApiIdentity:
    return AuthApiIdentity(
        client=httpx.Client(base_url="http://auth/api/v1/", transport=httpx.MockTransport(handler)),
        circuit_breaker=kwargs.pop(
            "circuit_breaker", CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30)
        ),
        **kwargs,
    )


def test_cliente_confere_o_token_na_auth_api_e_le_o_sub() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"success": True, "data": {"permissions": []}})

    token = _jwt('{"sub": "user-7"}')
    assert _identity(handler).authenticate(token, "corr-1") == "user-7"
    assert seen[0].url.path == f"/api/v1/{PERMISSIONS_PATH}"
    assert seen[0].headers["Authorization"] == f"Bearer {token}"
    assert seen[0].headers["X-Correlation-ID"] == "corr-1"


@pytest.mark.parametrize(
    ("status_code", "error"),
    [
        (401, AccessTokenRejectedError),
        (403, PasswordChangeRequiredError),
        (500, IdentityUnavailableError),
        (404, IdentityUnavailableError),
    ],
)
def test_cliente_traduz_as_respostas_da_auth_api(status_code: int, error: type) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, json={})

    with pytest.raises(error):
        _identity(handler, max_retries=0).authenticate(_jwt('{"sub": "u"}'), None)


def test_cliente_sem_sub_recusa_o_token() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": {"permissions": []}})

    with pytest.raises(AccessTokenRejectedError):
        _identity(handler).authenticate("token-opaco", None)


def test_cliente_com_rede_fora_e_circuito_aberto_fica_indisponivel() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        raise httpx.ConnectError("fora", request=request)

    identity = _identity(
        handler,
        max_retries=1,
        circuit_breaker=CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30),
    )
    with pytest.raises(IdentityUnavailableError):
        identity.authenticate(_jwt('{"sub": "u"}'), None)
    assert len(calls) == 2
    with pytest.raises(IdentityUnavailableError):
        identity.authenticate(_jwt('{"sub": "u"}'), None)
    assert len(calls) == 2
