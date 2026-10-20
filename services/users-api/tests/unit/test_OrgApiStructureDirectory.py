from __future__ import annotations

import httpx
import pytest

from users_api.application.errors import InvalidFieldError
from users_api.application.ports.invitation import (
    StructureReadDeniedError,
    StructureUnavailableError,
)
from users_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from users_api.infrastructure.clients.org_api_structure_directory import (
    OrgApiStructureDirectory,
)

PROPERTY = {"id": "property-1", "name": "Sede Curitiba", "status": "active", "type": "hotel"}
TYPE_SECTORS = {"type": "hotel", "sectors": [{"id": "sector-reception", "name": "Recepção"}]}
SECTOR = {"id": "sector-reception", "name": "Recepção", "status": "active"}
SECTOR_JOB_TITLES = {
    "sectorId": "sector-reception",
    "jobTitles": [{"id": "jt-recep", "code": "CAR-0001", "name": "Recepcionista", "status": "active"}],
}


def _ok(data: dict) -> httpx.Response:
    return httpx.Response(200, json={"success": True, "data": data})


def _not_found(code: str) -> httpx.Response:
    return httpx.Response(404, json={"success": False, "error": {"code": code, "message": "x"}})


def _directory(routes: dict[str, httpx.Response], requests: list | None = None) -> OrgApiStructureDirectory:
    def handler(request: httpx.Request) -> httpx.Response:
        if requests is not None:
            requests.append(request)
        return routes[request.url.path.removeprefix("/api/v1/")]

    return OrgApiStructureDirectory(
        httpx.Client(base_url="http://org/api/v1/", transport=httpx.MockTransport(handler)),
        CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        max_retries=0,
    )


def _routes() -> dict[str, httpx.Response]:
    return {
        "properties/property-1": _ok(PROPERTY),
        "property-types/hotel/sectors": _ok(TYPE_SECTORS),
        "sectors/sector-reception": _ok(SECTOR),
        "sectors/sector-reception/job-titles": _ok(SECTOR_JOB_TITLES),
    }


def _resolve(directory: OrgApiStructureDirectory):
    return directory.resolve_link("property-1", "sector-reception", "jt-recep", "token-1", "corr-1")


def test_DevolveOsNomesERepassaTokenECorrelacao() -> None:
    requests: list[httpx.Request] = []

    names = _resolve(_directory(_routes(), requests))

    assert (names.property.name, names.sector.name, names.job_title.name) == (
        "Sede Curitiba",
        "Recepção",
        "Recepcionista",
    )
    assert [r.url.path for r in requests] == [
        "/api/v1/properties/property-1",
        "/api/v1/property-types/hotel/sectors",
        "/api/v1/sectors/sector-reception",
        "/api/v1/sectors/sector-reception/job-titles",
    ]
    assert all(r.headers["Authorization"] == "Bearer token-1" for r in requests)
    assert all(r.headers["X-Correlation-ID"] == "corr-1" for r in requests)


def test_PropriedadeEmImplantacaoAceita() -> None:
    routes = _routes()
    routes["properties/property-1"] = _ok(PROPERTY | {"status": "implementation"})

    assert _resolve(_directory(routes)).property.id == "property-1"


@pytest.mark.parametrize(
    ("path", "response", "field"),
    [
        ("properties/property-1", _not_found("PROPERTY_NOT_FOUND"), "propertyId"),
        ("properties/property-1", _ok(PROPERTY | {"status": "inactive"}), "propertyId"),
        ("property-types/hotel/sectors", _ok({"type": "hotel", "sectors": []}), "sectorId"),
        ("sectors/sector-reception", _not_found("SECTOR_NOT_FOUND"), "sectorId"),
        ("sectors/sector-reception", _ok(SECTOR | {"status": "inactive"}), "sectorId"),
        ("sectors/sector-reception/job-titles", _ok({"sectorId": "s", "jobTitles": []}), "jobTitleId"),
        (
            "sectors/sector-reception/job-titles",
            _ok({"sectorId": "s", "jobTitles": [SECTOR_JOB_TITLES["jobTitles"][0] | {"status": "inactive"}]}),
            "jobTitleId",
        ),
    ],
    ids=[
        "propriedade-inexistente",
        "propriedade-inativa",
        "setor-fora-do-tipo",
        "setor-inexistente",
        "setor-inativo",
        "cargo-fora-do-setor",
        "cargo-inativo",
    ],
)
def test_VinculoIncompativelRecusaOCampo(path: str, response: httpx.Response, field: str) -> None:
    routes = _routes()
    routes[path] = response

    with pytest.raises(InvalidFieldError) as error:
        _resolve(_directory(routes))

    assert error.value.field == field


@pytest.mark.parametrize(
    ("path", "permission"),
    [
        ("properties/property-1", "structures.properties.read"),
        ("sectors/sector-reception/job-titles", "structures.sectors.read"),
    ],
)
@pytest.mark.parametrize("status_code", [401, 403])
def test_RecusaDeEstruturaInformaAPermissao(path: str, permission: str, status_code: int) -> None:
    routes = _routes()
    routes[path] = httpx.Response(status_code, json={"success": False, "error": {"code": "FORBIDDEN"}})

    with pytest.raises(StructureReadDeniedError) as error:
        _resolve(_directory(routes))

    assert error.value.required_permission == permission


@pytest.mark.parametrize(
    "response",
    [httpx.Response(503), httpx.Response(404), httpx.Response(200, json={"success": True})],
    ids=["503", "404-sem-codigo", "sem-data"],
)
def test_RespostaInutilizavelEhIndisponibilidade(response: httpx.Response) -> None:
    routes = _routes()
    routes["sectors/sector-reception"] = response

    with pytest.raises(StructureUnavailableError):
        _resolve(_directory(routes))
