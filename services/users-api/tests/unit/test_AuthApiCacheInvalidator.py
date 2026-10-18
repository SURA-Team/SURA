"""Chamada a `invalidateAuthorizationCache` da Auth API (TASK-USER-004, ADR-030)."""

from __future__ import annotations

import httpx
import pytest

from users_api.application.errors import AuthorizationCacheUnavailableError
from users_api.infrastructure.auth_api_cache_invalidator import (
    AuthApiAuthorizationCacheInvalidator,
)


def _invalidator(handler, max_retries: int = 1) -> AuthApiAuthorizationCacheInvalidator:
    client = httpx.Client(base_url="http://auth-api", transport=httpx.MockTransport(handler))

    return AuthApiAuthorizationCacheInvalidator(client, max_retries=max_retries)


def test_EnviaAllEOIdentificadorDeCorrelacao() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(204)

    _invalidator(handler).invalidate_all("corr-1")

    assert len(requests) == 1
    assert requests[0].method == "POST"
    assert requests[0].url.path == "/auth/authorization-cache/invalidations"
    assert requests[0].read() == b'{"all":true}'
    assert requests[0].headers["X-Correlation-ID"] == "corr-1"


def test_Repete5xxEConcluiNaConfirmacao() -> None:
    responses = iter([httpx.Response(503), httpx.Response(204)])

    _invalidator(lambda request: next(responses)).invalidate_all(None)


@pytest.mark.parametrize("status_code", [503, 404, 401])
def test_SemConfirmacaoLevantaIndisponibilidade(status_code: int) -> None:
    with pytest.raises(AuthorizationCacheUnavailableError):
        _invalidator(lambda request: httpx.Response(status_code)).invalidate_all(None)


def test_FalhaDeConexaoLevantaIndisponibilidade() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        raise httpx.ConnectError("sem conexao", request=request)

    with pytest.raises(AuthorizationCacheUnavailableError):
        _invalidator(handler, max_retries=1).invalidate_all(None)

    assert calls == 2
