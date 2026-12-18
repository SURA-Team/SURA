"""Cliente de `lookupPropertiesByIds` e `lookupJobTitlesByIds` (SPEC-013, T084; research D10)."""

from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest

from users_api.application.ports.structure_names import StructureNamesUnavailableError
from users_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from users_api.infrastructure.clients.org_api_structure_names import (
    OrgApiStructureNames,
)

Handler = Callable[[httpx.Request], httpx.Response]


def _client(
    handler: Handler,
    breaker: CircuitBreaker | None = None,
    service_token: Callable[[], str | None] | None = None,
) -> OrgApiStructureNames:
    return OrgApiStructureNames(
        httpx.Client(base_url="http://org/api/v1/", transport=httpx.MockTransport(handler)),
        breaker or CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30),
        max_retries=1,
        env="test",
        service_token=service_token,
    )


def _ok(*items: dict) -> httpx.Response:
    return httpx.Response(200, json={"success": True, "data": {"items": list(items)}})


def test_ConsultaAsPropriedadesPelosIdsComCorrelacaoESemCredencialDeUsuario() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok({"id": "property-2", "name": "Hotel Centro", "type": "hotel", "status": "active"})

    names = _client(handler).property_names(["property-2", "property-9", "property-2"], "corr-1")

    assert names == {"property-2": "Hotel Centro"}
    [request] = seen
    assert request.url.path == "/api/v1/properties/lookup"
    assert request.url.params.multi_items() == [("id", "property-2"), ("id", "property-9")]
    assert request.headers["X-Correlation-ID"] == "corr-1"
    assert "Authorization" not in request.headers


def test_ConsultaOsCargosNaRotaDeCargos() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok({"id": "jt-recep", "name": "Recepcionista", "status": "inactive"})

    assert _client(handler).job_title_names(["jt-recep"], None) == {"jt-recep": "Recepcionista"}
    assert seen[0].url.path == "/api/v1/job-titles/lookup"
    assert "X-Correlation-ID" not in seen[0].headers


def test_TokenDeServicoVaiNoAuthorizationQuandoExiste() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok()

    _client(handler, service_token=lambda: "token-servico").property_names(["p"], "corr-1")

    assert seen[0].headers["Authorization"] == "Bearer token-servico"


def test_DivideEmLotesDe100() -> None:
    batches: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        batches.append(len(request.url.params.get_list("id")))
        return _ok()

    _client(handler).property_names([f"p-{number}" for number in range(150)], "corr-1")

    assert batches == [100, 50]


@pytest.mark.parametrize("status", [401, 403, 404, 500, 503])
def test_RespostaDeErroViraIndisponibilidade(status: int) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json={"success": False})

    with pytest.raises(StructureNamesUnavailableError):
        _client(handler).property_names(["p"], "corr-1")


def test_FalhaDeRedeViraIndisponibilidadeDepoisDaRetentativa() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        raise httpx.ConnectError("sem rede", request=request)

    with pytest.raises(StructureNamesUnavailableError):
        _client(handler).job_title_names(["jt"], "corr-1")

    assert len(calls) == 2


def test_FormatoInvalidoViraIndisponibilidade() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return _ok({"id": 10, "name": "X"})

    with pytest.raises(StructureNamesUnavailableError):
        _client(handler).property_names(["p"], "corr-1")


def test_CircuitoAbertoNaoChamaOServico() -> None:
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(500)

    client = _client(handler, breaker)
    with pytest.raises(StructureNamesUnavailableError):
        client.property_names(["p"], "corr-1")
    with pytest.raises(StructureNamesUnavailableError):
        client.property_names(["p"], "corr-1")

    assert len(calls) == 2  # a primeira chamada e a retentativa; a segunda, barrada
