"""Token de servico nas chamadas da senha temporaria a Auth API (ADR-031; SPEC-010, D11)."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any

import httpx
import pytest

from users_api.api import dependencies
from users_api.infrastructure.clients.auth_api_temporary_password_issuer import (
    AuthApiTemporaryPasswordIssuer,
)
from users_api.infrastructure.clients.auth_api_temporary_password_revoker import (
    AuthApiTemporaryPasswordRevoker,
)
from users_api.infrastructure.clients.service_token import AUTH_AUDIENCE

TokenSource = Callable[[], str | None] | None
OK = {"success": True, "data": {"userId": "user-1", "expiresAt": "2026-12-08T13:00:00Z"}}


def _transport(requests: list[httpx.Request]) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=OK)

    return httpx.Client(base_url="http://auth/api/v1/", transport=httpx.MockTransport(handler))


def _revoke(client: httpx.Client, token: TokenSource) -> None:
    AuthApiTemporaryPasswordRevoker(client, service_token=token).revoke("user-1", "chave-1", "c-1")


def _issue(client: httpx.Client, token: TokenSource) -> None:
    AuthApiTemporaryPasswordIssuer(client, service_token=token).issue("user-1", "chave-1", "c-1")


@pytest.mark.parametrize("call", [_revoke, _issue], ids=["revogacao", "emissao"])
def test_TokenDeServicoVaiEmAuthorization(call: Callable[..., None]) -> None:
    requests: list[httpx.Request] = []

    call(_transport(requests), lambda: "token-servico")

    [request] = requests
    assert request.headers["Authorization"] == "Bearer token-servico"
    assert request.headers["Idempotency-Key"] == "chave-1"
    assert request.headers["X-Correlation-ID"] == "c-1"


@pytest.mark.parametrize("call", [_revoke, _issue], ids=["revogacao", "emissao"])
@pytest.mark.parametrize("token", [None, lambda: None], ids=["sem-segredo", "sem-token-da-auth"])
def test_SemTokenAChamadaSegueSemAuthorization(
    call: Callable[..., None], token: TokenSource
) -> None:
    requests: list[httpx.Request] = []

    call(_transport(requests), token)

    assert "Authorization" not in requests[0].headers


class FakeProvider:
    def token_for(self, audience: str, correlation_id: str | None = None) -> str:
        del correlation_id
        return f"token-{audience}"


@pytest.fixture
def with_provider(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    factories = (
        dependencies.get_temporary_password_revoker,
        dependencies.get_temporary_password_issuer,
    )
    monkeypatch.setattr(
        dependencies, "build_service_token_provider", lambda settings: FakeProvider()
    )
    for factory in factories:
        factory.cache_clear()
    yield
    for factory in factories:
        factory.cache_clear()


def test_ALigacaoDaApiPedeOTokenDaAuthApi(with_provider: None) -> None:
    revoker: Any = dependencies.get_temporary_password_revoker()
    issuer: Any = dependencies.get_temporary_password_issuer()

    assert AUTH_AUDIENCE == "autenticacao-e-acessos"
    assert revoker._service_token() == "token-autenticacao-e-acessos"
    assert issuer._service_token() == "token-autenticacao-e-acessos"
