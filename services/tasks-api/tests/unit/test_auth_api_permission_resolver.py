"""Resolucao de permissoes pela Auth API (SPEC-035, T019; D3).

Copiado de `org-api/tests/unit/test_AuthApiPermissionResolver.py`.
"""

from __future__ import annotations

import base64
import json
from collections.abc import Callable

import httpx
import pytest

from tasks_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PasswordChangeRequiredError,
    PermissionResolutionUnavailableError,
)
from tasks_api.domain.permissions import GrantedPermission
from tasks_api.infrastructure.clients.auth_api_permission_resolver import (
    AuthApiPermissionResolver,
)
from tasks_api.infrastructure.clients.circuit_breaker import CircuitBreaker


def _token(sub: str = "user-1") -> str:
    def encode(value: dict[str, str]) -> str:
        raw = base64.urlsafe_b64encode(json.dumps(value).encode()).decode()
        return raw.rstrip("=")

    return f"{encode({'alg': 'RS256'})}.{encode({'sub': sub})}.assinatura"


def _resolver(
    handler: Callable[[httpx.Request], httpx.Response],
    breaker: CircuitBreaker | None = None,
) -> AuthApiPermissionResolver:
    client = httpx.Client(base_url="http://auth-api/api/v1", transport=httpx.MockTransport(handler))
    return AuthApiPermissionResolver(
        client=client,
        circuit_breaker=breaker or CircuitBreaker(failure_threshold=3, reset_timeout_seconds=30),
    )


def _ok(permissions: list[dict[str, str]]) -> httpx.Response:
    return httpx.Response(200, json={"success": True, "data": {"permissions": permissions}})


def test_ResolveRepassaTokenECorrelacaoEDevolvePermissoes() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok(
            [
                {"code": "structures.properties.read"},
                {"code": "structures.properties.update", "scope": "property"},
            ]
        )

    token = _token("user-42")
    principal = _resolver(handler).resolve(token, correlation_id="corr-1")

    assert seen[0].url.path == "/api/v1/auth/me/permissions"
    assert seen[0].headers["Authorization"] == f"Bearer {token}"
    assert seen[0].headers["X-Correlation-ID"] == "corr-1"
    assert principal.user_id == "user-42"
    assert principal.permissions == (
        GrantedPermission("structures.properties.read"),
        GrantedPermission("structures.properties.update", scope="property"),
    )


def test_ResolveSemPrefixoNaBaseChamaARotaDoMock() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok([])

    client = httpx.Client(base_url="http://toxiproxy:8667", transport=httpx.MockTransport(handler))
    AuthApiPermissionResolver(
        client=client,
        circuit_breaker=CircuitBreaker(failure_threshold=3, reset_timeout_seconds=30),
    ).resolve(_token(), correlation_id=None)

    assert seen[0].url.path == "/auth/me/permissions"


def test_ResolveConverte401EmTokenRecusado() -> None:
    resolver = _resolver(lambda request: httpx.Response(401, json={"success": False}))

    with pytest.raises(AccessTokenRejectedError):
        resolver.resolve(_token(), correlation_id=None)


def test_ResolveConverte403EmTrocaDeSenhaObrigatoria() -> None:
    resolver = _resolver(lambda request: httpx.Response(403, json={"success": False}))

    with pytest.raises(PasswordChangeRequiredError):
        resolver.resolve(_token(), correlation_id=None)


@pytest.mark.parametrize("status_code", [400, 404, 503])
def test_ResolveTrataOutrasRespostasComoIndisponibilidade(status_code: int) -> None:
    resolver = _resolver(lambda request: httpx.Response(status_code, json={}))

    with pytest.raises(PermissionResolutionUnavailableError):
        resolver.resolve(_token(), correlation_id=None)


@pytest.mark.parametrize("status_code", [400, 403, 404])
def test_RespostaDaAuthApiAte4xxNaoContaComoFalhaDoCircuitBreaker(status_code: int) -> None:
    breaker = CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30)
    resolver = _resolver(lambda request: httpx.Response(status_code, json={}), breaker)

    for _ in range(5):
        with pytest.raises((PasswordChangeRequiredError, PermissionResolutionUnavailableError)):
            resolver.resolve(_token(), correlation_id=None)

    # Se o circuito tivesse aberto, a chamada seguinte nem chegaria a Auth API.
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        return _ok([])

    _resolver(handler, breaker).resolve(_token(), correlation_id=None)

    assert calls["count"] == 1


def test_RespostaDaAuthApiAcimaDe500ContaComoFalhaDoCircuitBreaker() -> None:
    breaker = CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30)
    resolver = _resolver(lambda request: httpx.Response(503, json={}), breaker)

    for _ in range(2):
        with pytest.raises(PermissionResolutionUnavailableError):
            resolver.resolve(_token(), correlation_id=None)

    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        return _ok([])

    with pytest.raises(PermissionResolutionUnavailableError):
        _resolver(handler, breaker).resolve(_token(), correlation_id=None)

    assert calls["count"] == 0


def test_ResolveRecusaCorpoForaDoContrato() -> None:
    resolver = _resolver(lambda request: httpx.Response(200, json={"data": {}}))

    with pytest.raises(PermissionResolutionUnavailableError):
        resolver.resolve(_token(), correlation_id=None)


def test_ResolveRetentaUmaVezAposFalhaDeRede() -> None:
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        if calls["count"] == 1:
            raise httpx.ConnectTimeout("timeout", request=request)
        return _ok([{"code": "structures.properties.read"}])

    principal = _resolver(handler).resolve(_token(), correlation_id=None)

    assert calls["count"] == 2
    assert principal.has_unrestricted("structures.properties.read") is True


def test_ResolveDesisteDepoisDaRetentativa() -> None:
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        raise httpx.ReadTimeout("timeout", request=request)

    with pytest.raises(PermissionResolutionUnavailableError):
        _resolver(handler).resolve(_token(), correlation_id=None)

    assert calls["count"] == 2


def test_CircuitoAbertoImpedeAChamada() -> None:
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        return httpx.Response(503, json={})

    resolver = _resolver(handler, CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30))

    with pytest.raises(PermissionResolutionUnavailableError):
        resolver.resolve(_token(), correlation_id=None)
    calls_before = calls["count"]
    with pytest.raises(PermissionResolutionUnavailableError):
        resolver.resolve(_token(), correlation_id=None)

    assert calls["count"] == calls_before


def test_TokenSemFormatoJwtResolveSemUsuario() -> None:
    resolver = _resolver(lambda request: _ok([]))

    assert resolver.resolve("token-opaco", correlation_id=None).user_id is None
