from __future__ import annotations

import httpx
import pytest

from users_api.application.errors import SessionRevocationUnavailableError
from users_api.infrastructure.clients.auth_api_session_revoker import (
    AuthApiSessionRevoker,
)


def _revoker(handler, max_retries: int = 1) -> AuthApiSessionRevoker:
    client = httpx.Client(base_url="http://auth/api/v1/", transport=httpx.MockTransport(handler))
    return AuthApiSessionRevoker(client, max_retries=max_retries)


def test_EnviaChaveIdempotenteECorrelacaoNaRotaDaAuth031() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"success": True, "data": {"userId": "user 1"}})

    _revoker(handler).revoke_all("user 1", "chave-1", "corr-1")

    [request] = requests
    assert request.method == "POST"
    assert request.url.raw_path == b"/api/v1/auth/users/user%201/sessions/revoke"
    assert request.headers["Idempotency-Key"] == "chave-1"
    assert request.headers["X-Correlation-ID"] == "corr-1"


def test_Repete5xxEConexaoComAMesmaChaveEConcluiNaConfirmacao() -> None:
    answers = iter([httpx.ConnectError("caiu"), httpx.Response(502), httpx.Response(200)])
    keys: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        keys.append(request.headers["Idempotency-Key"])
        answer = next(answers)
        if isinstance(answer, Exception):
            raise answer
        return answer

    _revoker(handler, max_retries=2).revoke_all("user-1", "chave-1", None)

    assert keys == ["chave-1", "chave-1", "chave-1"]


@pytest.mark.parametrize("status_code", [404, 422, 503])
def test_SemConfirmacaoLevantaIndisponibilidade(status_code: int) -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(status_code)

    with pytest.raises(SessionRevocationUnavailableError):
        _revoker(handler).revoke_all("user-1", "chave-1", None)

    # 4xx nao muda na repeticao; 5xx e repetido.
    assert calls == (2 if status_code >= 500 else 1)


def test_TimeoutERespostaDesconhecida() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("sem resposta", request=request)

    with pytest.raises(SessionRevocationUnavailableError):
        _revoker(handler, max_retries=0).revoke_all("user-1", "chave-1", None)
