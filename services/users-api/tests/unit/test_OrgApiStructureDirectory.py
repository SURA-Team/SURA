from __future__ import annotations

import httpx
import pytest

from users_api.application.errors import InvalidFieldError
from users_api.application.ports.invitation import (
    StructureReadDeniedError,
    StructureUnavailableError,
)
from users_api.application.ports.permission_resolver import AccessTokenRejectedError
from users_api.domain.invitation import NamedRef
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
def test_RecusaDeEstruturaInformaAPermissao(path: str, permission: str) -> None:
    routes = _routes()
    routes[path] = httpx.Response(403, json={"success": False, "error": {"code": "FORBIDDEN"}})

    with pytest.raises(StructureReadDeniedError) as error:
        _resolve(_directory(routes))

    assert error.value.required_permission == permission


@pytest.mark.parametrize(
    "path",
    ["properties/property-1", "sectors/sector-reception/job-titles"],
)
def test_CredencialRecusadaPorEstruturaContinua401(path: str) -> None:
    # TASK-AUTH-028: o token expirou entre a Auth API e Estrutura; o cliente renova, nao e 403.
    routes = _routes()
    routes[path] = httpx.Response(
        401, json={"success": False, "error": {"code": "AUTH_ACCESS_TOKEN_FAILED"}}
    )

    with pytest.raises(AccessTokenRejectedError):
        _resolve(_directory(routes))


def _name_routes() -> dict[str, httpx.Response]:
    return {
        "properties/property-1": _ok(PROPERTY),
        "sectors/sector-reception": _ok(SECTOR),
        "sectors/sector-kitchen": _ok(SECTOR | {"id": "sector-kitchen", "name": "Cozinha"}),
        "job-titles/jt-recep": _ok({"id": "jt-recep", "name": "Recepcionista", "status": "inactive"}),
    }


def _names(directory: OrgApiStructureDirectory):
    return directory.names(
        ["property-1", "property-1"],
        ["sector-reception", "sector-kitchen", "sector-reception"],
        ["jt-recep", "jt-recep"],
        "token-1",
        "corr-1",
    )


def test_NomesConsultamUmaVezPorIdDistinto() -> None:
    requests: list[httpx.Request] = []

    names = _names(_directory(_name_routes(), requests))

    # Cargo inativo continua com nome: a lista nao valida a situacao.
    assert names.link("property-1", "sector-kitchen", "jt-recep").job_title.name == "Recepcionista"
    assert names.sectors == {"sector-reception": "Recepção", "sector-kitchen": "Cozinha"}
    assert [r.url.path for r in requests] == [
        "/api/v1/properties/property-1",
        "/api/v1/sectors/sector-reception",
        "/api/v1/sectors/sector-kitchen",
        "/api/v1/job-titles/jt-recep",
    ]
    assert all(r.headers["Authorization"] == "Bearer token-1" for r in requests)


def test_NomesTrazemOResponsavelDaPropriedadeSemOutraConsulta() -> None:
    requests: list[httpx.Request] = []
    routes = _name_routes()
    routes["properties/property-1"] = _ok(PROPERTY | {"managerId": "user-10", "managerName": "Ana Prado"})

    names = _names(_directory(routes, requests))

    assert names.managers["property-1"] == NamedRef("user-10", "Ana Prado")
    assert len(requests) == 4


@pytest.mark.parametrize(
    "manager",
    [{}, {"managerId": "user-10"}, {"managerName": "Ana Prado"}, {"managerId": "", "managerName": "Ana"}],
    ids=["sem-responsavel", "sem-nome", "sem-id", "id-vazio"],
)
def test_PropriedadeSemResponsavelCompletoFicaSemGestor(manager: dict) -> None:
    routes = _name_routes()
    routes["properties/property-1"] = _ok(PROPERTY | manager)

    assert _names(_directory(routes)).managers == {}


def test_RecusaDeEstruturaNosNomesInformaAPermissaoDoCargo() -> None:
    routes = _name_routes()
    routes["job-titles/jt-recep"] = httpx.Response(403, json={"success": False, "error": {"code": "FORBIDDEN"}})

    with pytest.raises(StructureReadDeniedError) as error:
        _names(_directory(routes))

    assert error.value.required_permission == "structures.jobTitles.read"


@pytest.mark.parametrize(
    "response",
    [_not_found("SECTOR_NOT_FOUND"), _ok({"id": "sector-kitchen"})],
    ids=["404", "sem-nome"],
)
def test_NomeAusenteEhIndisponibilidade(response: httpx.Response) -> None:
    routes = _name_routes()
    routes["sectors/sector-kitchen"] = response

    with pytest.raises(StructureUnavailableError):
        _names(_directory(routes))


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


# SPEC-013, historia 4: o gestor derivado (RN-ORG-118) e o principal de `managers`
# (pesquisa D4, ADR-040); `managerId` e `managerName`, obsoletos, ficam como alternativa.


def _manager_of(prop: dict) -> NamedRef | None:
    routes = _name_routes()
    routes["properties/property-1"] = _ok(PROPERTY | prop)

    return _names(_directory(routes)).managers.get("property-1")


def test_Cenario4_3_GestorDerivadoEOPrincipalDeManagers() -> None:
    manager = _manager_of(
        {
            "managers": [
                {"id": "user-11", "name": "Bruno Carvalho", "primary": False},
                {"id": "user-10", "name": "Ana Prado", "primary": True},
            ],
            # O espelho obsoleto traz o mesmo principal; `managers` e lido primeiro.
            "managerId": "user-10",
            "managerName": "Ana Prado",
        }
    )

    assert manager == NamedRef("user-10", "Ana Prado")


def test_Cenario4_3_ManagersPrevaleceSobreOsCamposObsoletos() -> None:
    manager = _manager_of(
        {
            "managers": [{"id": "user-12", "name": "Carla Dias", "primary": True}],
            "managerId": "user-10",
            "managerName": "Ana Prado",
        }
    )

    assert manager == NamedRef("user-12", "Carla Dias")


def test_Cenario4_3_SemManagersUsaManagerIdEManagerName() -> None:
    # Org-api anterior a SPEC-013: so os campos obsoletos.
    manager = _manager_of({"managerId": "user-10", "managerName": "Ana Prado"})

    assert manager == NamedRef("user-10", "Ana Prado")


def test_Cenario4_3_PrincipalSemNomeUsaOsCamposObsoletos() -> None:
    # Sem resposta do Servico de Usuarios, o org-api omite `name` (pesquisa D4).
    manager = _manager_of(
        {
            "managers": [{"id": "user-10", "primary": True}],
            "managerId": "user-10",
            "managerName": "Ana Prado",
        }
    )

    assert manager == NamedRef("user-10", "Ana Prado")


@pytest.mark.parametrize(
    "prop",
    [
        {"managers": []},
        {"managers": [{"id": "user-11", "name": "Bruno Carvalho", "primary": False}]},
        {"managers": [{"id": "user-10", "primary": True}]},
        {"managers": [{"id": "", "name": "Ana Prado", "primary": True}]},
        {"managers": [{"id": "user-10", "name": "Ana Prado", "primary": "true"}]},
        {"managers": "user-10"},
        {"managers": ["user-10"]},
    ],
    ids=[
        "lista-vazia",
        "sem-principal",
        "principal-sem-nome",
        "id-vazio",
        "primary-nao-booleano",
        "managers-nao-e-lista",
        "item-nao-e-objeto",
    ],
)
def test_Cenario4_3_SemPrincipalCompletoESemCamposObsoletosFicaSemGestor(prop: dict) -> None:
    assert _manager_of(prop) is None
