"""Cliente de listPropertyJobTitles do Servico de Usuarios (TASK-ORG-010, HLD geral 5.4)."""

from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest

from org_api.application.ports.collaborator_counter import (
    CollaboratorCountUnavailableError,
)
from org_api.application.ports.property_job_titles import (
    PropertyJobTitlesUnavailableError,
)
from org_api.infrastructure.clients import CircuitBreaker, UsersApiLinkCountClient

Handler = Callable[[httpx.Request], httpx.Response]


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def _client(
    handler: Handler, cache_ttl_seconds: float = 0.0, clock: Clock | None = None
) -> UsersApiLinkCountClient:
    return UsersApiLinkCountClient(
        client=httpx.Client(
            base_url="http://users-api/api/v1", transport=httpx.MockTransport(handler)
        ),
        circuit_breaker=CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30),
        cache_ttl_seconds=cache_ttl_seconds,
        clock=clock or Clock(),
    )


def _ok_for(request: httpx.Request) -> httpx.Response:
    items = [
        {"propertyId": pid, "jobTitleIds": [f"job-{pid}-a", f"job-{pid}-b"]}
        for pid in request.url.params.get_list("propertyId")
    ]
    return httpx.Response(200, json={"success": True, "data": {"items": items}})


def test_ConsultaAsPropriedadesEmUmaChamadaComTokenECorrelacao() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok_for(request)

    reader = _client(handler).job_titles_for_request("token-usuario", "corr-1")
    result = reader.job_title_ids_by_property(["p-1", "p-2", "p-1"])

    assert result == {"p-1": ("job-p-1-a", "job-p-1-b"), "p-2": ("job-p-2-a", "job-p-2-b")}
    [request] = seen
    assert request.url.path == "/api/v1/users/property-job-titles"
    assert request.url.params.get_list("propertyId") == ["p-1", "p-2"]
    assert request.headers["Authorization"] == "Bearer token-usuario"
    assert request.headers["X-Correlation-ID"] == "corr-1"


def test_MaisDeCemPropriedadesViramVariasChamadas() -> None:
    seen: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(len(request.url.params.get_list("propertyId")))
        return _ok_for(request)

    reader = _client(handler).job_titles_for_request("t", None)
    result = reader.job_title_ids_by_property([f"p-{i}" for i in range(150)])

    assert len(result) == 150
    assert seen == [100, 50]


def test_UsaOCacheDaContagemPorPropriedadeEVenceNoPrazo() -> None:
    seen: list[httpx.Request] = []
    clock = Clock()

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok_for(request)

    reader = _client(handler, cache_ttl_seconds=60, clock=clock).job_titles_for_request("t", None)
    reader.job_title_ids_by_property(["p-1"])
    reader.job_title_ids_by_property(["p-1", "p-2"])
    clock.now += 61
    reader.job_title_ids_by_property(["p-1"])

    assert [r.url.params.get_list("propertyId") for r in seen] == [["p-1"], ["p-2"], ["p-1"]]


def test_FalhaNaoEntraNoCache() -> None:
    responses = [httpx.Response(500), httpx.Response(500)]
    seen: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(1)
        return responses.pop(0) if responses else _ok_for(request)

    reader = _client(handler, cache_ttl_seconds=60).job_titles_for_request("t", None)
    with pytest.raises(PropertyJobTitlesUnavailableError):
        reader.job_title_ids_by_property(["p-1"])

    assert reader.job_title_ids_by_property(["p-1"]) == {"p-1": ("job-p-1-a", "job-p-1-b")}


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(500),
        httpx.Response(403, json={"success": False}),
        httpx.Response(200, json={"success": True, "data": {"items": []}}),
        httpx.Response(
            200,
            json={"success": True, "data": {"items": [{"propertyId": "p-1", "jobTitleIds": "x"}]}},
        ),
        httpx.Response(
            200,
            json={"success": True, "data": {"items": [{"propertyId": "p-1", "jobTitleIds": [1]}]}},
        ),
        httpx.Response(200, text="nao e json"),
    ],
)
def test_RespostaComErroOuForaDoContratoFicaIndisponivel(response: httpx.Response) -> None:
    reader = _client(lambda request: response).job_titles_for_request("t", None)

    with pytest.raises(PropertyJobTitlesUnavailableError):
        reader.job_title_ids_by_property(["p-1"])


def test_OCircuitBreakerECompartilhadoComAContagemPorPropriedade() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("fora", request=request)

    client = _client(handler)
    reader = client.job_titles_for_request("t", None)
    for _ in range(2):
        with pytest.raises(PropertyJobTitlesUnavailableError):
            reader.job_title_ids_by_property(["p-1"])

    with pytest.raises(CollaboratorCountUnavailableError):
        client.for_request("t", None).count_active_collaborators(["p-1"])
