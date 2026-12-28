"""Cliente de countSectorUserLinks do Servico de Usuarios (TASK-USER-012, HLD geral 5.4).

Timeout, retentativa e circuit breaker sao os mesmos da contagem por propriedade; a
contagem por setor nao usa cache, porque decide uma escrita.
"""

from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest

from org_api.application.ports.collaborator_counter import (
    CollaboratorCountUnavailableError,
)
from org_api.application.ports.sector_link_counter import (
    SectorLinkCount,
    SectorLinkCountUnavailableError,
)
from org_api.infrastructure.clients import (
    CircuitBreaker,
    UsersApiLinkCountClient,
    UsersApiSectorLinkCounter,
)

Handler = Callable[[httpx.Request], httpx.Response]


def _client(
    handler: Handler,
    breaker: CircuitBreaker | None = None,
    cache_ttl_seconds: float = 0.0,
) -> UsersApiLinkCountClient:
    return UsersApiLinkCountClient(
        client=httpx.Client(
            base_url="http://users-api/api/v1", transport=httpx.MockTransport(handler)
        ),
        circuit_breaker=breaker or CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30),
        cache_ttl_seconds=cache_ttl_seconds,
    )


def _ok_for(request: httpx.Request) -> httpx.Response:
    items = [
        {
            "sectorId": sector_id,
            "propertyId": property_id,
            "linkedUsersCount": 1 if sector_id == "s-1" else 0,
            "pendingInvitationsCount": 2 if property_id == "p-2" else 0,
        }
        for sector_id in request.url.params.get_list("sectorId")
        for property_id in request.url.params.get_list("propertyId")
    ]
    return httpx.Response(200, json={"success": True, "data": {"items": items}})


def _counter(client: UsersApiLinkCountClient) -> UsersApiSectorLinkCounter:
    return client.sector_counter_for_request("token-usuario", "corr-1")


def test_ContaOsParesEmUmaChamadaComTokenECorrelacao() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok_for(request)

    counts = _counter(_client(handler)).count(["s-1", "s-2", "s-1"], ["p-1", "p-2"])

    assert counts == {
        ("s-1", "p-1"): SectorLinkCount(1, 0),
        ("s-1", "p-2"): SectorLinkCount(1, 2),
        ("s-2", "p-1"): SectorLinkCount(0, 0),
        ("s-2", "p-2"): SectorLinkCount(0, 2),
    }
    [request] = seen
    assert request.url.path == "/api/v1/users/sector-link-counts"
    assert request.url.params.get_list("sectorId") == ["s-1", "s-2"]
    assert request.url.params.get_list("propertyId") == ["p-1", "p-2"]
    assert request.headers["Authorization"] == "Bearer token-usuario"
    assert request.headers["X-Correlation-ID"] == "corr-1"


def test_MaisDeCemPropriedadesOuSetoresViramVariasChamadas() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok_for(request)

    sectors = [f"s-{i}" for i in range(101)]
    properties = [f"p-{i}" for i in range(150)]

    counts = _counter(_client(handler)).count(sectors, properties)

    assert len(counts) == 101 * 150
    assert [
        (len(r.url.params.get_list("sectorId")), len(r.url.params.get_list("propertyId")))
        for r in seen
    ] == [(100, 100), (100, 50), (1, 100), (1, 50)]


def test_SemSetorOuSemPropriedadeNaoChamaOServico() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("nao deveria chamar")

    counter = _counter(_client(handler))

    assert counter.count([], ["p-1"]) == {}
    assert counter.count(["s-1"], []) == {}


def test_NaoUsaCacheMesmoComOCacheDaContagemPorPropriedadeLigado() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok_for(request)

    counter = _counter(_client(handler, cache_ttl_seconds=60))
    counter.count(["s-1"], ["p-1"])
    counter.count(["s-1"], ["p-1"])

    assert len(seen) == 2


def test_RetentaUmaVezAFalhaDeRede() -> None:
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        if len(attempts) == 1:
            raise httpx.ConnectError("fora", request=request)
        return _ok_for(request)

    counts = _counter(_client(handler)).count(["s-1"], ["p-1"])

    assert counts == {("s-1", "p-1"): SectorLinkCount(1, 0)}
    assert len(attempts) == 2


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(500),
        httpx.Response(403, json={"success": False}),
        httpx.Response(200, json={"success": True, "data": {"items": []}}),
        httpx.Response(200, json={"success": True, "data": {"items": "x"}}),
        httpx.Response(200, text="nao e json"),
    ],
)
def test_RespostaComErroOuForaDoContratoFicaIndisponivel(response: httpx.Response) -> None:
    with pytest.raises(SectorLinkCountUnavailableError):
        _counter(_client(lambda request: response)).count(["s-1"], ["p-1"])


@pytest.mark.parametrize("value", [-1, True, "3", None])
def test_ContagemInvalidaFicaIndisponivel(value: object) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        item = {
            "sectorId": "s-1",
            "propertyId": "p-1",
            "linkedUsersCount": value,
            "pendingInvitationsCount": 0,
        }
        return httpx.Response(200, json={"success": True, "data": {"items": [item]}})

    with pytest.raises(SectorLinkCountUnavailableError):
        _counter(_client(handler)).count(["s-1"], ["p-1"])


def test_CircuitBreakerAbertoNaoChamaOServicoEFicaIndisponivel() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        raise httpx.ConnectError("fora", request=request)

    counter = _counter(_client(handler))
    for _ in range(2):
        with pytest.raises(SectorLinkCountUnavailableError):
            counter.count(["s-1"], ["p-1"])
    made = len(calls)

    with pytest.raises(SectorLinkCountUnavailableError):
        counter.count(["s-1"], ["p-1"])

    assert len(calls) == made


def test_OCircuitBreakerECompartilhadoComAContagemPorPropriedade() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("fora", request=request)

    client = _client(handler)
    counter = _counter(client)
    for _ in range(2):
        with pytest.raises(SectorLinkCountUnavailableError):
            counter.count(["s-1"], ["p-1"])

    with pytest.raises(CollaboratorCountUnavailableError):
        client.for_request("token", None).count_active_collaborators(["p-1"])
