from __future__ import annotations

import httpx
import pytest

from users_api.application.ports.job_title_roles import (
    JobTitleDirectoryUnavailableError,
    JobTitleReadDeniedError,
)
from users_api.application.ports.permission_resolver import AccessTokenRejectedError
from users_api.infrastructure.clients import org_api_job_title_directory
from users_api.infrastructure.clients.auth_api_permission_resolver import (
    DEPENDENCY_LOGGER_NAME,
)
from users_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from users_api.infrastructure.clients.org_api_job_title_directory import (
    OrgApiJobTitleDirectory,
)


def _directory(handler, max_retries: int = 1, threshold: int = 5) -> OrgApiJobTitleDirectory:
    client = httpx.Client(base_url="http://org/api/v1/", transport=httpx.MockTransport(handler))
    return OrgApiJobTitleDirectory(
        client, CircuitBreaker(failure_threshold=threshold, reset_timeout_seconds=30), max_retries
    )


def _job_title(status: str) -> httpx.Response:
    return httpx.Response(200, json={"success": True, "data": {"id": "jt 1", "status": status}})


def test_RepassaBearerECorrelacaoEDevolveASituacao() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return _job_title("inactive")

    assert _directory(handler).get_status("jt 1", "token-1", "corr-1") == "inactive"
    [request] = requests
    assert request.url.raw_path == b"/api/v1/job-titles/jt%201"
    assert request.headers["Authorization"] == "Bearer token-1"
    assert request.headers["X-Correlation-ID"] == "corr-1"


def test_JobTitleNotFoundEhCargoInexistente() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"success": False, "error": {"code": "JOB_TITLE_NOT_FOUND"}})

    assert _directory(handler).get_status("jt-x", "t", None) is None


@pytest.mark.parametrize(
    ("status_code", "error"),
    [(401, AccessTokenRejectedError), (403, JobTitleReadDeniedError)],
)
def test_RecusaDeQuemChamaNaoEhIndisponibilidadeNemFalhaDoCircuito(
    status_code: int, error: type[Exception]
) -> None:
    # TASK-AUTH-028: o 401 continua credencial recusada; so o 403 e falta de leitura.
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, json={"success": False, "error": {"code": "FORBIDDEN"}})

    directory = _directory(handler, threshold=1)
    for _ in range(2):
        with pytest.raises(error):
            directory.get_status("jt-1", "t", None)


@pytest.mark.parametrize("status_code", [404, 503])
def test_OutraRespostaEhIndisponibilidade(status_code: int) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, json={"success": False, "error": {"code": "OUTRO"}})

    with pytest.raises(JobTitleDirectoryUnavailableError):
        _directory(handler).get_status("jt-1", "t", None)


def test_LogaNoLoggerJsonDosOutrosClientes() -> None:
    assert org_api_job_title_directory.logger.name == DEPENDENCY_LOGGER_NAME
    assert org_api_job_title_directory.logger.handlers


def test_RepeteConexaoE5xxEConcluiNaResposta() -> None:
    answers = iter([httpx.ConnectError("caiu"), httpx.Response(502), _job_title("active")])

    def handler(request: httpx.Request) -> httpx.Response:
        answer = next(answers)
        if isinstance(answer, Exception):
            raise answer
        return answer

    assert _directory(handler, max_retries=2).get_status("jt-1", "t", None) == "active"


def test_RespostaSemSituacaoEhIndisponibilidade() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"success": True, "data": {"id": "jt-1"}})

    with pytest.raises(JobTitleDirectoryUnavailableError):
        _directory(handler).get_status("jt-1", "t", None)


def test_CircuitoAbertoNaoChamaOOrgApi() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        raise httpx.ConnectError("caiu")

    directory = _directory(handler, max_retries=0, threshold=1)
    with pytest.raises(JobTitleDirectoryUnavailableError):
        directory.get_status("jt-1", "t", None)
    with pytest.raises(JobTitleDirectoryUnavailableError):
        directory.get_status("jt-1", "t", None)

    assert calls == 1
