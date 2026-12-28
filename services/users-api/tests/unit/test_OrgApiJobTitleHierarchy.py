"""`getJobTitleAncestors` pelo cliente do org-api (TASK-USER-017, ADR-030)."""

from __future__ import annotations

import httpx
import pytest

from users_api.application.ports.invitation import (
    StructureReadDeniedError,
    StructureUnavailableError,
)
from users_api.application.ports.permission_resolver import AccessTokenRejectedError
from users_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from users_api.infrastructure.clients.org_api_job_title_hierarchy import (
    OrgApiJobTitleHierarchy,
)
from users_api.infrastructure.clients.org_api_structure_directory import (
    OrgApiStructureDirectory,
)

ANCESTORS = {
    "jobTitleId": "jt-recep",
    "ancestors": [
        {"id": "jt-gerente-recep", "code": "CAR-0002", "name": "Gerente de recepção", "status": "active"},
        {"id": "jt-gerente-hotel", "code": "CAR-0003", "name": "Gerente de hotel", "status": "active"},
    ],
}


def _hierarchy(response: httpx.Response, requests: list | None = None) -> OrgApiJobTitleHierarchy:
    def handler(request: httpx.Request) -> httpx.Response:
        if requests is not None:
            requests.append(request)
        return response

    return OrgApiJobTitleHierarchy(
        OrgApiStructureDirectory(
            httpx.Client(base_url="http://org/api/v1/", transport=httpx.MockTransport(handler)),
            CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
            max_retries=0,
        )
    )


def test_DevolveOsSuperioresDoImediatoAoTopoERepassaTokenECorrelacao() -> None:
    requests: list[httpx.Request] = []
    hierarchy = _hierarchy(httpx.Response(200, json={"success": True, "data": ANCESTORS}), requests)

    assert hierarchy.ancestors("jt-recep", "token-1", "corr-1") == ("jt-gerente-recep", "jt-gerente-hotel")
    [request] = requests
    assert request.url.path == "/api/v1/job-titles/jt-recep/ancestors"
    assert request.headers["Authorization"] == "Bearer token-1"
    assert request.headers["X-Correlation-ID"] == "corr-1"


def test_CargoNoTopoDevolveListaVazia() -> None:
    data = {"jobTitleId": "jt-topo", "ancestors": []}
    hierarchy = _hierarchy(httpx.Response(200, json={"success": True, "data": data}))

    assert hierarchy.ancestors("jt-topo", "t", None) == ()


def test_CargoDesconhecidoNaoTemSuperior() -> None:
    body = {"success": False, "error": {"code": "JOB_TITLE_NOT_FOUND", "message": "x"}}

    assert _hierarchy(httpx.Response(404, json=body)).ancestors("jt-x", "t", None) == ()


@pytest.mark.parametrize(
    "response",
    [
        # Rota ausente no org-api (`getJobTitleAncestors` ainda nao implementada).
        httpx.Response(404, json={"detail": "Not Found"}),
        httpx.Response(500, json={}),
        httpx.Response(200, json={"success": True, "data": {"jobTitleId": "jt-recep"}}),
        httpx.Response(200, json={"success": True, "data": {"ancestors": [{"name": "sem id"}]}}),
    ],
)
def test_RespostaInutilizavelEIndisponibilidade(response: httpx.Response) -> None:
    with pytest.raises(StructureUnavailableError):
        _hierarchy(response).ancestors("jt-recep", "t", None)


def test_RecusaDeQuemChamaEFaltaDeLeituraDeCargos() -> None:
    with pytest.raises(StructureReadDeniedError) as exc:
        _hierarchy(httpx.Response(403, json={})).ancestors("jt-recep", "t", None)

    assert exc.value.required_permission == "structures.jobTitles.read"


def test_CredencialRecusadaPorEstruturaContinua401() -> None:
    # TASK-AUTH-028: o 401 de Estrutura nao vira falta de permissao.
    with pytest.raises(AccessTokenRejectedError):
        _hierarchy(httpx.Response(401, json={})).ancestors("jt-recep", "t", None)
