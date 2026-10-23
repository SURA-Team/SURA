"""Chamada a `invalidateAuthorizationCache` da Auth API (TASK-USER-004, ADR-030)."""

from __future__ import annotations

import json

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


def test_InvalidaOsUsuariosInformadosSemRepeticao() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(204)

    _invalidator(handler).invalidate_users(["user-1", "user-2", "user-1"], "corr-1")

    assert [request.read() for request in requests] == [b'{"userIds":["user-1","user-2"]}']
    assert requests[0].headers["X-Correlation-ID"] == "corr-1"


def test_ListaVaziaNaoChamaAAuthApi() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("nao deveria chamar")

    _invalidator(handler).invalidate_users([], None)


def test_DivideEmLotesDeAte1000Usuarios() -> None:
    sizes: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sizes.append(len(json.loads(request.read())["userIds"]))
        return httpx.Response(204)

    _invalidator(handler).invalidate_users([f"user-{n}" for n in range(2001)], None)

    assert sizes == [1000, 1000, 1]


def test_LoteSemConfirmacaoLevantaIndisponibilidade() -> None:
    responses = iter([httpx.Response(204), httpx.Response(503), httpx.Response(503)])

    with pytest.raises(AuthorizationCacheUnavailableError):
        _invalidator(lambda request: next(responses)).invalidate_users(
            [f"user-{n}" for n in range(1500)], None
        )
