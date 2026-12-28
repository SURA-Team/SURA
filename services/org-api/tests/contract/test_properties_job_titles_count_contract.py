"""`jobTitlesCount` da propriedade no contrato HTTP (TASK-ORG-010, criterio 5).

O Servico de Usuarios e simulado no transporte HTTP do cliente real, seguindo
`listPropertyJobTitles` e `countPropertyUserLinks`. Pelo ADR-021, o resultado nao demonstra
sozinho a integracao com o servico real.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime

import httpx
import pytest
from property_contract_support import ContractContext, contract_context

from org_api.api.dependencies import (
    get_collaborator_counter,
    get_property_job_titles_reader,
    get_users_api_client,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.job_title import JobTitle, JobTitleData
from org_api.infrastructure.clients import CircuitBreaker, UsersApiLinkCountClient
from org_api.main import app

NOW = datetime(2026, 10, 22, tzinfo=UTC)


class UsersApiStub:
    def __init__(self) -> None:
        self.job_titles: dict[str, list[str]] = {}
        self.down = False
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.down:
            raise httpx.ConnectError("Servico de Usuarios fora do ar", request=request)
        ids = request.url.params.get_list("propertyId")
        if request.url.path.endswith("/property-job-titles"):
            items = [{"propertyId": pid, "jobTitleIds": self.job_titles.get(pid, [])} for pid in ids]
        else:
            items = [{"propertyId": pid, "collaboratorsCount": 0} for pid in ids]
        return httpx.Response(200, json={"success": True, "data": {"items": items}})


@pytest.fixture
def users() -> UsersApiStub:
    return UsersApiStub()


@pytest.fixture
def api(users: UsersApiStub) -> Iterator[ContractContext]:
    client = UsersApiLinkCountClient(
        client=httpx.Client(base_url="http://users-api/api/v1", transport=httpx.MockTransport(users)),
        circuit_breaker=CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30),
    )
    for context in contract_context():
        app.dependency_overrides.pop(get_collaborator_counter)
        app.dependency_overrides.pop(get_property_job_titles_reader)
        app.dependency_overrides[get_users_api_client] = lambda: client
        for number, active in ((1, True), (2, True), (3, False)):
            job_title = JobTitle.new(
                f"job-title-{number}", f"CAR-{number:04d}", JobTitleData(f"Cargo {number}"), NOW
            )
            context.job_titles.save(job_title if active else job_title.inactivate(NOW), NO_HISTORY)
        yield context


def test_CA5_DetalheTrazOsCargosDistintosAtivosDeQuemTemVinculoOficial(
    api: ContractContext, users: UsersApiStub
) -> None:
    created = api.create()
    users.job_titles[created["id"]] = ["job-title-1", "job-title-2", "job-title-3"]
    users.requests.clear()

    response = api.client.get(f"/api/v1/properties/{created['id']}", headers=api.headers())

    assert response.status_code == 200
    assert response.json()["data"]["jobTitlesCount"] == 2
    paths = [request.url.path for request in users.requests]
    assert "/api/v1/users/property-job-titles" in paths


def test_CA5_ListagemTrazOJobTitlesCountDeCadaPropriedadeEmUmaConsulta(
    api: ContractContext, users: UsersApiStub
) -> None:
    first = api.create(name="Hotel A", document="11111111000191")
    second = api.create(name="Hotel B", document="22222222000191")
    users.job_titles[first["id"]] = ["job-title-2"]
    users.requests.clear()

    response = api.client.get("/api/v1/properties", headers=api.headers())

    counts = [(item["id"], item["jobTitlesCount"]) for item in response.json()["data"]["items"]]
    assert counts == [(first["id"], 1), (second["id"], 0)]
    [request] = [r for r in users.requests if r.url.path.endswith("/property-job-titles")]
    assert request.url.params.get_list("propertyId") == [first["id"], second["id"]]


def test_CA5_SemServicoDeUsuariosAPropriedadeSaiSemJobTitlesCount(
    api: ContractContext, users: UsersApiStub
) -> None:
    created = api.create()
    users.down = True

    response = api.client.get(f"/api/v1/properties/{created['id']}", headers=api.headers())

    assert response.status_code == 200
    assert "jobTitlesCount" not in response.json()["data"]
