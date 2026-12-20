"""Cliente de Estrutura Organizacional do acesso as pastas (SPEC-002, T010; ADR-031)."""

from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest

from files_api.application.ports.organization_directory import (
    DirectoryProperty,
    DirectorySector,
    ManagedUnits,
    PropertyInfo,
)
from files_api.application.ports.user_access_directory import DirectoryUnavailableError
from files_api.domain.folder import PropertyType
from files_api.infrastructure.clients import CircuitBreaker
from files_api.infrastructure.clients.internal_http import InternalHttpCaller
from files_api.infrastructure.clients.org_api_managed_units import (
    OrgApiManagedUnitsClient,
)

Handler = Callable[[httpx.Request], httpx.Response]


class FakeTokens:
    def __init__(self) -> None:
        self.audiences: list[str] = []

    def token_for(self, audience: str, correlation_id: str | None = None) -> str:
        self.audiences.append(audience)
        return "token-servico"

    def invalidate(self, audience: str) -> None:
        del audience


def _client(handler: Handler, tokens: FakeTokens | None = None) -> OrgApiManagedUnitsClient:
    caller = InternalHttpCaller(
        "org-api",
        httpx.Client(base_url="http://org/api/v1/", transport=httpx.MockTransport(handler)),
        CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        max_retries=1,
        service_tokens=tokens or FakeTokens(),  # type: ignore[arg-type]
        audience="estrutura-organizacional",
    )
    return OrgApiManagedUnitsClient(caller)


def _ok(data: object) -> httpx.Response:
    return httpx.Response(200, json={"success": True, "data": data})


def test_ResponsabilidadesDaPessoaComTokenECorrelacao() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok(
            {
                "userId": "u-1",
                "properties": [{"propertyId": "p-hotel"}],
                "propertySectors": [{"propertyId": "p-sede", "sectorId": "s-fin"}],
            }
        )

    tokens = FakeTokens()
    units = _client(handler, tokens).get_managed_units("u-1", "corr-9")

    assert units == ManagedUnits(
        properties=frozenset({"p-hotel"}),
        property_sectors=frozenset({("p-sede", "s-fin")}),
    )
    assert seen[0].url.path == "/api/v1/managed-units/u-1"
    assert seen[0].headers["Authorization"] == "Bearer token-servico"
    assert seen[0].headers["X-Correlation-ID"] == "corr-9"
    assert tokens.audiences == ["estrutura-organizacional"]


def test_PessoaDesconhecidaVoltaComListasVazias() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return _ok({"userId": "u-x", "properties": [], "propertySectors": []})

    assert _client(handler).get_managed_units("u-x", None) == ManagedUnits()


def test_TipoENomeDasPropriedades() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params.get_list("id") == ["p-sede", "p-hotel"]
        return _ok(
            {
                "items": [
                    {"id": "p-sede", "name": "Sede", "type": "headquarters", "status": "active"},
                    {"id": "p-hotel", "name": "Hotel", "type": "hotel", "status": "inactive"},
                ]
            }
        )

    found = _client(handler).lookup_properties(["p-sede", "p-hotel", "p-sede"], None)

    assert found["p-sede"] == PropertyInfo("p-sede", "Sede", PropertyType.HEADQUARTERS)
    assert found["p-hotel"].property_type is PropertyType.HOTEL


def test_ListaDasPropriedadesComOsSetores() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/v1/properties/directory"
        return _ok(
            {
                "items": [
                    {
                        "id": "p-sede",
                        "name": "Sede",
                        "type": "headquarters",
                        "sectors": [{"id": "s-fin", "name": "Financeiro"}],
                    }
                ]
            }
        )

    assert _client(handler).list_property_directory(None) == (
        DirectoryProperty(
            "p-sede", "Sede", PropertyType.HEADQUARTERS, (DirectorySector("s-fin", "Financeiro"),)
        ),
    )


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(503),
        _ok({"properties": [{"propertyId": 1}], "propertySectors": []}),
        _ok({"userId": "u-1"}),
    ],
)
def test_FalhaOuRespostaForaDoContratoViraIndisponibilidade(response: httpx.Response) -> None:
    with pytest.raises(DirectoryUnavailableError):
        _client(lambda request: response).get_managed_units("u-1", None)


def test_TipoDePropriedadeDesconhecidoViraIndisponibilidade() -> None:
    response = _ok({"items": [{"id": "p", "name": "P", "type": "resort", "status": "active"}]})
    with pytest.raises(DirectoryUnavailableError):
        _client(lambda request: response).lookup_properties(["p"], None)


def test_ResponsaveisDaUnidadeComESemSetor() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok({"userIds": ["u-1", "u-2"]})

    client = _client(handler)

    assert client.get_unit_managers("p-sede", "s-fin", "corr-1") == ("u-1", "u-2")
    client.get_unit_managers("p-hotel", None, "corr-2")
    assert seen[0].url.path == "/api/v1/unit-managers"
    assert dict(seen[0].url.params) == {"propertyId": "p-sede", "sectorId": "s-fin"}
    assert dict(seen[1].url.params) == {"propertyId": "p-hotel"}
