from __future__ import annotations

import json
from datetime import UTC, datetime

import httpx
import pytest

from users_api.application.errors import TemporaryPasswordUnavailableError
from users_api.infrastructure.clients.auth_api_temporary_password_issuer import (
    AuthApiTemporaryPasswordIssuer,
)

OK = httpx.Response(200, json={"success": True, "data": {"userId": "u-1", "expiresAt": "2026-10-21T13:00:00Z"}})


def _issuer(*answers: httpx.Response | Exception, requests: list | None = None, retries: int = 1):
    queue = list(answers)

    def handler(request: httpx.Request) -> httpx.Response:
        if requests is not None:
            requests.append(request)
        answer = queue.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    client = httpx.Client(base_url="http://auth/api/v1/", transport=httpx.MockTransport(handler))
    return AuthApiTemporaryPasswordIssuer(client, max_retries=retries)


def test_DevolveExpiresAtERepassaChaveECorrelacao() -> None:
    requests: list[httpx.Request] = []

    expires_at = _issuer(OK, requests=requests).issue("u 1", "chave-1", "corr-1")

    assert expires_at == datetime(2026, 10, 21, 13, 0, tzinfo=UTC)
    [request] = requests
    assert request.method == "POST"
    assert request.url.raw_path == b"/api/v1/auth/users/u%201/temporary-password"
    assert request.headers["Idempotency-Key"] == "chave-1"
    assert request.headers["X-Correlation-ID"] == "corr-1"


def test_SemFinalidadeAChamadaDoConviteContinuaSemCorpo() -> None:
    requests: list[httpx.Request] = []

    _issuer(OK, requests=requests).issue("u-1", "chave-1", None)

    [request] = requests
    assert request.content == b""
    assert "Content-Type" not in request.headers


def test_ReativacaoEnviaAFinalidadeEmTodasAsTentativas() -> None:
    """SPEC-016, research D5: mesma chave, mesma correlacao e mesmo corpo na repeticao."""

    requests: list[httpx.Request] = []

    _issuer(httpx.Response(503), OK, requests=requests).issue(
        "u-1", "reativacao-1", "corr-1", purpose="reactivation"
    )

    assert len(requests) == 2
    for request in requests:
        assert json.loads(request.content) == {"purpose": "reactivation"}
        assert request.headers["Idempotency-Key"] == "reativacao-1"
        assert request.headers["X-Correlation-ID"] == "corr-1"


def test_RepeteConexaoE5xxComAMesmaChave() -> None:
    requests: list[httpx.Request] = []

    _issuer(httpx.ConnectError("caiu"), OK, requests=requests).issue("u-1", "chave-1", None)
    _issuer(httpx.Response(503), OK).issue("u-1", "chave-1", None)

    assert {r.headers["Idempotency-Key"] for r in requests} == {"chave-1"}


@pytest.mark.parametrize(
    "answer",
    [
        httpx.Response(409, json={"success": False, "error": {"code": "USER_INVALID_STATE"}}),
        httpx.Response(200, json={"success": True, "data": {"userId": "u-1"}}),
        httpx.Response(200, json={"success": True, "data": {"expiresAt": "2026-10-21T13:00:00"}}),
    ],
    ids=["4xx-nao-repete", "sem-expires-at", "sem-fuso"],
)
def test_SemConfirmacaoUtilizavelLevantaIndisponibilidade(answer: httpx.Response) -> None:
    with pytest.raises(TemporaryPasswordUnavailableError):
        _issuer(answer).issue("u-1", "chave-1", None)


def test_DepoisDasRetentativasLevantaIndisponibilidade() -> None:
    with pytest.raises(TemporaryPasswordUnavailableError):
        _issuer(httpx.Response(503), httpx.Response(503)).issue("u-1", "chave-1", None)
