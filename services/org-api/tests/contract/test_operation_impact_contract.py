"""As cinco consultas previas de impacto (SPEC-010, T056; FR-017 e D6).

Usa a ligacao real do `org-api`, com o Servico de Usuarios simulado no transporte HTTP
(ADR-021). Cada consulta e comparada com a propria acao e com o contrato de Estrutura
Organizacional.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
import yaml
from inactivation_blocks_support import (
    OPERATIONS,
    BlockedOperation,
    request,
    save_property,
)
from structure_integration_support import ADMIN, IntegrationContext
from sura_common.contract_testing import assert_matches_contract

from org_api.api.dependencies import get_permission_resolver
from org_api.api.routes import (
    job_titles_router,
    properties_router,
    property_types_router,
    sectors_router,
)
from org_api.domain.audit import AuditCategory
from org_api.domain.permissions import GrantedPermission, Principal
from org_api.main import app

CONTRACT = (
    Path(__file__).resolve().parents[4]
    / "docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml"
)


@dataclass(frozen=True)
class Preview:
    """Consulta previa de uma acao: `operationId`, caminho no contrato e parametro da retirada."""

    operation_id: str
    contract_path: str
    item_parameter: str | None = None


PREVIEWS = {
    "inactivateProperty": Preview(
        "getPropertyInactivationImpact", "/properties/{id}/inactivation-impact"
    ),
    "inactivateSector": Preview("getSectorInactivationImpact", "/sectors/{id}/inactivation-impact"),
    "inactivateJobTitle": Preview(
        "getJobTitleInactivationImpact", "/job-titles/{id}/inactivation-impact"
    ),
    "replacePropertyTypeSectors": Preview(
        "getPropertyTypeSectorsRemovalImpact",
        "/property-types/{type}/sectors/removal-impact",
        "sectorId",
    ),
    "replaceSectorJobTitles": Preview(
        "getSectorJobTitlesRemovalImpact",
        "/sectors/{id}/job-titles/removal-impact",
        "jobTitleId",
    ),
}
ROUTERS = (properties_router, job_titles_router, sectors_router, property_types_router)
INACTIVATIONS = [name for name, preview in PREVIEWS.items() if preview.item_parameter is None]
REMOVALS = [name for name, preview in PREVIEWS.items() if preview.item_parameter is not None]
# Os efeitos de cada operacao sem nada a cancelar nem a reorganizar (data-model.md).
NO_IMPACT_DETAILS: dict[str, dict[str, Any]] = {
    "inactivateProperty": {"linkedUsersCount": 0, "effects": {"pendingInvitationsCount": 0}},
    "inactivateSector": {
        "propertyTypes": [],
        "effects": {"pendingInvitationsCount": 0, "removedJobTitlesCount": 0},
    },
    "inactivateJobTitle": {
        "linkedUsersCount": 0,
        "effects": {"pendingInvitationsCount": 0, "subordinatesCount": 0},
    },
    "replacePropertyTypeSectors": {"sectors": [], "effects": {"pendingInvitationsCount": 0}},
    "replaceSectorJobTitles": {"jobTitles": [], "effects": {"pendingInvitationsCount": 0}},
}


@pytest.fixture(scope="module")
def contract() -> dict[str, Any]:
    return yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))


def _listed(name: str, operation: BlockedOperation) -> list[str]:
    """Itens da lista atual, todos retirados pela acao de `OPERATIONS`."""

    state = operation.state()
    if name == "replacePropertyTypeSectors":
        return list(state.sector_ids)
    if name == "replaceSectorJobTitles":
        return list(state.job_title_ids)

    return []


def _path(name: str, action_path: str) -> str:
    if name in REMOVALS:
        return f"/api/v1{action_path}/removal-impact"

    return f"/api/v1{action_path.removesuffix('/inactivate')}/inactivation-impact"


def _preview(
    integ: IntegrationContext,
    name: str,
    operation: BlockedOperation,
    *,
    items: list[str] | None = None,
    headers: dict[str, str] | None = None,
):
    parameter = PREVIEWS[name].item_parameter
    items = _listed(name, operation) if items is None else items

    return integ.client.get(
        _path(name, operation.path),
        params=[(parameter, item) for item in items] if parameter else None,
        headers=integ.headers if headers is None else headers,
    )


def _as_principal(*permissions: GrantedPermission) -> None:
    class Resolver:
        def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
            del access_token, correlation_id
            return Principal(user_id="user-1", permissions=permissions)

    app.dependency_overrides[get_permission_resolver] = Resolver


def _error(response) -> tuple[int, dict[str, Any]]:  # type: ignore[no-untyped-def]
    return response.status_code, response.json()["error"]


# Cada funcao poe, ao lado do impedimento, o que a acao cancelaria ou reorganizaria, e
# devolve os `effects` esperados.
def _fill_property(integ: IntegrationContext, operation: BlockedOperation) -> dict[str, int]:
    integ.users.property_counts[operation.state().property_id] = (4, 3)

    return {"pendingInvitationsCount": 3}


def _fill_sector(integ: IntegrationContext, operation: BlockedOperation) -> dict[str, int]:
    sector_id = operation.state().sector_id
    job_titles = [integ.create_job_title(name)["id"] for name in ("Camareira", "Concierge")]
    assert integ.replace_sector_job_titles(sector_id, job_titles).status_code == 200
    integ.users.structure_counts[(sector_id, None)] = (7, 3)

    return {"pendingInvitationsCount": 3, "removedJobTitlesCount": 2}


def _fill_job_title(integ: IntegrationContext, operation: BlockedOperation) -> dict[str, int]:
    job_title_id = operation.state().job_title_id
    child = integ.create_job_title("Auxiliar")["id"]
    response = integ.client.put(
        f"/api/v1/job-titles/{child}/parent",
        json={"parentJobTitleId": job_title_id},
        headers=integ.headers,
    )
    assert response.status_code == 200, response.text
    integ.users.structure_counts[(None, job_title_id)] = (4, 3)

    return {"pendingInvitationsCount": 3, "subordinatesCount": 1}


def _fill_type(integ: IntegrationContext, operation: BlockedOperation) -> dict[str, int]:
    """Um segundo setor, so com convites: entra no total e nao aparece entre os que impedem."""

    [blocked] = operation.state().sector_ids
    other = integ.create_sector("Cozinha")["id"]
    assert integ.replace_type_sectors("hotel", [blocked, other]).status_code == 200
    integ.users.counts.update({(blocked, "property-1"): (4, 2), (other, "property-1"): (0, 1)})

    return {"pendingInvitationsCount": 3}


def _fill_list(integ: IntegrationContext, operation: BlockedOperation) -> dict[str, int]:
    """Um segundo cargo, so com convites: entra no total e nao aparece entre os que impedem."""

    state = operation.state()
    [blocked] = state.job_title_ids
    other = integ.create_job_title("Concierge")["id"]
    response = integ.replace_sector_job_titles(state.sector_id, [blocked, other])
    assert response.status_code == 200
    integ.users.structure_counts.update(
        {(state.sector_id, blocked): (4, 2), (state.sector_id, other): (0, 1)}
    )

    return {"pendingInvitationsCount": 3}


FILL: dict[str, Callable[[IntegrationContext, BlockedOperation], dict[str, int]]] = {
    "inactivateProperty": _fill_property,
    "inactivateSector": _fill_sector,
    "inactivateJobTitle": _fill_job_title,
    "replacePropertyTypeSectors": _fill_type,
    "replaceSectorJobTitles": _fill_list,
}


@pytest.mark.parametrize("name", PREVIEWS)
def test_BloqueadaResponde200ComOMesmoCodigoEDetailsDo409DaAcao(
    integ: IntegrationContext, name: str
) -> None:
    operation = OPERATIONS[name](integ)
    operation.block()
    effects = FILL[name](integ, operation)

    response = _preview(integ, name, operation)
    # A lista ganhou uma versao em `FILL`; os registros continuam na primeira.
    if_match = f'"v{operation.state().version}"' if operation.etag else None
    refused = request(integ, operation, if_match)

    assert refused.status_code == 409, refused.text
    error = refused.json()["error"]
    assert response.status_code == 200, response.text
    assert response.json() == {
        "success": True,
        "data": {"blocked": True, "code": error["code"], "details": error["details"]},
    }
    assert error["code"] == operation.blocked_code
    assert error["details"]["effects"] == effects


@pytest.mark.parametrize("name", PREVIEWS)
def test_BloqueadaSemEfeitosTrazOsValoresZero(integ: IntegrationContext, name: str) -> None:
    operation = OPERATIONS[name](integ)
    operation.block()

    response = _preview(integ, name, operation)

    assert response.status_code == 200, response.text
    assert response.json()["data"] == {
        "blocked": True,
        "code": operation.blocked_code,
        "details": operation.blocked_details,
    }


@pytest.mark.parametrize("name", PREVIEWS)
def test_SemImpedimentoTrazCodeNuloEOsEfeitosComZero(integ: IntegrationContext, name: str) -> None:
    operation = OPERATIONS[name](integ)

    response = _preview(integ, name, operation)

    assert response.status_code == 200, response.text
    assert response.json() == {
        "success": True,
        "data": {"blocked": False, "code": None, "details": NO_IMPACT_DETAILS[name]},
    }


@pytest.mark.parametrize("blocked", [False, True])
@pytest.mark.parametrize("name", PREVIEWS)
def test_NadaEGravadoAuditadoNemCancelado(
    integ: IntegrationContext, name: str, blocked: bool
) -> None:
    operation = OPERATIONS[name](integ)
    if blocked:
        operation.block()
    integ.users.pending_invitations = 3
    before = operation.state()
    events = list(integ.audit.list_events())
    integ.users.requests.clear()

    assert _preview(integ, name, operation).status_code == 200

    assert operation.state() == before
    assert list(integ.audit.list_events()) == events
    assert integ.users.cancellations == []
    assert {item.method for item in integ.users.requests} == {"GET"}
    assert integ.users.pending_invitations == 3


@pytest.mark.parametrize("name", PREVIEWS)
def test_DepoisDaConsultaAAcaoAindaUsaAMesmaVersao(integ: IntegrationContext, name: str) -> None:
    operation = OPERATIONS[name](integ)
    assert _preview(integ, name, operation).status_code == 200

    assert request(integ, operation, operation.etag).status_code == operation.success_status


@pytest.mark.parametrize("name", PREVIEWS)
def test_SemTokenRetorna401(integ: IntegrationContext, name: str) -> None:
    operation = OPERATIONS[name](integ)
    integ.users.requests.clear()

    status, error = _error(_preview(integ, name, operation, headers={}))

    assert (status, error["code"]) == (401, "AUTH_ACCESS_TOKEN_FAILED")
    assert integ.users.requests == []


@pytest.mark.parametrize("granted", ["sem-permissao", "so-com-escopo"])
@pytest.mark.parametrize("name", PREVIEWS)
def test_SemAPermissaoIrrestritaRetornaOMesmo403DaAcao(
    integ: IntegrationContext, contract: dict[str, Any], name: str, granted: str
) -> None:
    """Todas as outras permissoes nao bastam; a da acao so com escopo tambem nao."""

    operation = OPERATIONS[name](integ)
    required = contract["paths"][PREVIEWS[name].contract_path]["get"]["x-sura-permissao"]
    others = [item for item in ADMIN.permissions if item.code != required]
    assert len(others) == len(ADMIN.permissions) - 1
    scoped = [GrantedPermission(required, "property"), GrantedPermission(required, "sector")]
    _as_principal(*others, *(scoped if granted == "so-com-escopo" else []))
    integ.users.requests.clear()

    preview = _error(_preview(integ, name, operation))

    assert integ.audit.list_events()[-1].category is AuditCategory.SECURITY
    assert preview == _error(request(integ, operation, operation.etag))
    assert (preview[0], preview[1]["code"]) == (403, "FORBIDDEN")
    assert preview[1]["details"] == {"requiredPermission": required}
    assert integ.users.requests == []


@pytest.mark.parametrize("name", PREVIEWS)
def test_ComSoAPermissaoDaAcaoResponde200(
    integ: IntegrationContext, contract: dict[str, Any], name: str
) -> None:
    operation = OPERATIONS[name](integ)
    required = contract["paths"][PREVIEWS[name].contract_path]["get"]["x-sura-permissao"]
    _as_principal(GrantedPermission(required))

    assert _preview(integ, name, operation).status_code == 200


# O tipo de propriedade e um enum: nao ha registro inexistente nem inativo.
@pytest.mark.parametrize(
    ("name", "path", "code"),
    [
        ("inactivateProperty", "/properties/nao-existe/inactivate", "PROPERTY_NOT_FOUND"),
        ("inactivateSector", "/sectors/nao-existe/inactivate", "SECTOR_NOT_FOUND"),
        ("inactivateJobTitle", "/job-titles/nao-existe/inactivate", "JOB_TITLE_NOT_FOUND"),
        ("replaceSectorJobTitles", "/sectors/nao-existe/job-titles", "SECTOR_NOT_FOUND"),
    ],
)
def test_RegistroInexistenteRetornaOMesmo404DaAcao(
    integ: IntegrationContext, name: str, path: str, code: str
) -> None:
    operation = OPERATIONS[name](integ)
    parameter = PREVIEWS[name].item_parameter
    integ.users.requests.clear()

    preview = _error(
        integ.client.get(
            _path(name, path),
            params={parameter: "item-1"} if parameter else None,
            headers=integ.headers,
        )
    )
    action = _error(
        integ.client.request(
            operation.method,
            f"/api/v1{path}",
            json=operation.body,
            headers={**integ.headers, "If-Match": '"v1"'},
        )
    )

    assert preview == action
    assert (preview[0], preview[1]["code"]) == (404, code)
    assert integ.users.requests == []


@pytest.mark.parametrize("name", INACTIVATIONS)
def test_RegistroJaInativoRetornaOMesmo409DaAcao(integ: IntegrationContext, name: str) -> None:
    operation = OPERATIONS[name](integ)
    assert request(integ, operation, operation.etag).status_code == 200
    integ.users.requests.clear()

    preview = _error(_preview(integ, name, operation))

    assert preview == _error(request(integ, operation, '"v2"' if operation.etag else None))
    assert preview[0] == 409
    assert preview[1]["code"].endswith("_ALREADY_INACTIVE")
    assert integ.users.requests == []


def test_RetiradaDeCargoDeSetorInativoRetornaOMesmo409DaAcao(integ: IntegrationContext) -> None:
    name = "replaceSectorJobTitles"
    operation = OPERATIONS[name](integ)
    items = _listed(name, operation)
    assert integ.inactivate_sector(operation.state().sector_id).status_code == 200

    preview = _error(_preview(integ, name, operation, items=items))

    assert preview == _error(request(integ, operation, operation.etag))
    assert (preview[0], preview[1]["code"]) == (409, "SECTOR_ALREADY_INACTIVE")


@pytest.mark.parametrize("failure", ["fora-do-ar", "erro-500"])
@pytest.mark.parametrize("name", PREVIEWS)
def test_SemServicoDeUsuariosRetornaOMesmo503DaAcao(
    integ: IntegrationContext, name: str, failure: str
) -> None:
    operation = OPERATIONS[name](integ)
    operation.block()
    if failure == "fora-do-ar":
        integ.users.down = True
    else:
        integ.users.status_code = 500

    preview = _error(_preview(integ, name, operation))

    assert preview == _error(request(integ, operation, operation.etag))
    assert (preview[0], preview[1]["code"]) == (503, "SERVICE_UNAVAILABLE")


@pytest.mark.parametrize("name", REMOVALS)
def test_ItemForaDaListaAtualRetorna400NoCampoDoSingular(
    integ: IntegrationContext, name: str
) -> None:
    """Vale para o inexistente e para o que existe sem estar na lista, mesmo junto de um valido."""

    operation = OPERATIONS[name](integ)
    create = integ.create_sector if name == "replacePropertyTypeSectors" else integ.create_job_title
    unlisted = create("Cozinha")["id"]
    integ.users.requests.clear()

    for item in ("nao-existe", unlisted):
        items = [*_listed(name, operation), item]
        status, error = _error(_preview(integ, name, operation, items=items))

        assert (status, error["code"]) == (400, "VALIDATION_ERROR")
        assert error["details"] == {"field": PREVIEWS[name].item_parameter}
        assert item not in str(error)
    assert integ.users.requests == []


@pytest.mark.parametrize(
    "items",
    [[], [""], ["x" * 65], [f"item-{number}" for number in range(101)]],
    ids=["nenhum", "vazio", "longo-demais", "101-itens"],
)
@pytest.mark.parametrize("name", REMOVALS)
def test_ForaDe1A100ItensOuItemInvalidoRetorna400(
    integ: IntegrationContext, name: str, items: list[str]
) -> None:
    operation = OPERATIONS[name](integ)

    status, error = _error(_preview(integ, name, operation, items=items))

    assert (status, error["code"]) == (400, "VALIDATION_ERROR")
    assert error["details"] == {"field": PREVIEWS[name].item_parameter}


def test_RetiradaDe100SetoresEAceita(integ: IntegrationContext) -> None:
    save_property(integ)
    sectors = [integ.create_sector(f"Setor {number}")["id"] for number in range(100)]
    assert integ.replace_type_sectors("hotel", sectors).status_code == 200
    integ.users.counts.update({(sector, "property-1"): (0, 1) for sector in sectors})

    response = integ.client.get(
        "/api/v1/property-types/hotel/sectors/removal-impact",
        params=[("sectorId", sector) for sector in sectors],
        headers=integ.headers,
    )

    assert response.status_code == 200, response.text
    assert response.json()["data"]["details"]["effects"] == {"pendingInvitationsCount": 100}


def test_RetiradaDe100CargosEAceita(integ: IntegrationContext) -> None:
    sector = integ.create_sector()["id"]
    job_titles = [integ.create_job_title(f"Cargo {number}")["id"] for number in range(100)]
    assert integ.replace_sector_job_titles(sector, job_titles).status_code == 200
    integ.users.structure_counts.update({(sector, item): (0, 1) for item in job_titles})

    response = integ.client.get(
        f"/api/v1/sectors/{sector}/job-titles/removal-impact",
        params=[("jobTitleId", item) for item in job_titles],
        headers=integ.headers,
    )

    assert response.status_code == 200, response.text
    assert response.json()["data"]["details"]["effects"] == {"pendingInvitationsCount": 100}


@pytest.mark.parametrize("name", REMOVALS)
def test_ItemRepetidoContaUmaVezSo(integ: IntegrationContext, name: str) -> None:
    """Conjunto, como na substituicao e em `lookupPropertiesByIds`."""

    operation = OPERATIONS[name](integ)
    operation.block()
    FILL[name](integ, operation)
    items = _listed(name, operation)

    once = _preview(integ, name, operation, items=items)
    repeated = _preview(integ, name, operation, items=[*reversed(items), *items])

    assert once.status_code == repeated.status_code == 200
    assert repeated.json() == once.json()


@pytest.mark.parametrize("name", REMOVALS)
def test_ParametroDesconhecidoRetorna400(integ: IntegrationContext, name: str) -> None:
    """ADR-011; inclui o nome no plural, do corpo da substituicao."""

    operation = OPERATIONS[name](integ)
    parameter = PREVIEWS[name].item_parameter
    [item] = _listed(name, operation)

    for unknown in ("dryRun", f"{parameter}s"):
        response = integ.client.get(
            _path(name, operation.path),
            params={parameter: item, unknown: "valor"},
            headers=integ.headers,
        )

        status, error = _error(response)
        assert (status, error["code"]) == (400, "VALIDATION_ERROR")
        assert error["details"] == {"field": unknown}


@pytest.mark.parametrize("parameter", ["dryRun", "sectorId"])
@pytest.mark.parametrize("name", INACTIVATIONS)
def test_InativacaoComParametroDeConsultaRetorna400(
    integ: IntegrationContext, contract: dict[str, Any], name: str, parameter: str
) -> None:
    """ADR-011 e plano, D30: as consultas previas de inativacao nao tem parametros."""

    operation = OPERATIONS[name](integ)

    response = integ.client.get(
        _path(name, operation.path), params={parameter: "valor-enviado"}, headers=integ.headers
    )

    status, error = _error(response)
    assert (status, error["code"]) == (400, "VALIDATION_ERROR")
    assert error["details"] == {"field": parameter}
    assert "valor-enviado" not in response.text
    documented = contract["paths"][PREVIEWS[name].contract_path]["get"]
    assert documented["responses"]["400"] == {"$ref": "#/components/responses/ValidationError"}
    assert _preview(integ, name, operation).status_code == 200


def test_TipoDePropriedadeDesconhecidoRetorna400(integ: IntegrationContext) -> None:
    status, error = _error(
        integ.client.get(
            "/api/v1/property-types/pousada/sectors/removal-impact",
            params={"sectorId": "sector-1"},
            headers=integ.headers,
        )
    )

    assert (status, error["code"]) == (400, "VALIDATION_ERROR")


def test_RetiradaDoTipoSemPropriedadeNaoTemImpacto(integ: IntegrationContext) -> None:
    """D21: sem propriedade do tipo, a acao tambem nao consulta o Servico de Usuarios."""

    sector = integ.create_sector()["id"]
    assert integ.replace_type_sectors("hotel", [sector]).status_code == 200
    integ.users.down = True

    response = integ.client.get(
        "/api/v1/property-types/hotel/sectors/removal-impact",
        params={"sectorId": sector},
        headers=integ.headers,
    )

    assert response.status_code == 200, response.text
    assert response.json()["data"] == {
        "blocked": False,
        "code": None,
        "details": NO_IMPACT_DETAILS["replacePropertyTypeSectors"],
    }


def _shape(value: Any) -> Any:
    """Nomes dos campos e tipos, sem os valores; a lista vale pelo primeiro item."""

    if isinstance(value, dict):
        return {key: _shape(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_shape(item) for item in value[:1]]

    return type(value).__name__


@pytest.mark.parametrize(("example", "blocked"), [("semBloqueio", False), ("comBloqueio", True)])
@pytest.mark.parametrize("name", PREVIEWS)
def test_ARespostaSegueOSchemaEOExemploDoContrato(
    integ: IntegrationContext, contract: dict[str, Any], name: str, example: str, blocked: bool
) -> None:
    operation = OPERATIONS[name](integ)
    if blocked:
        operation.block()

    body = _preview(integ, name, operation).json()

    documented = contract["paths"][PREVIEWS[name].contract_path]["get"]
    content = documented["responses"]["200"]["content"]["application/json"]
    expected = content["examples"][example]["value"]
    schemas = contract["components"]["schemas"]
    assert content["schema"]["$ref"] == "#/components/schemas/OperationImpactEnvelope"
    # Os dois schemas tem `additionalProperties: false` e todos os campos obrigatorios.
    assert set(body) == set(schemas["OperationImpactEnvelope"]["required"])
    assert set(body["data"]) == set(schemas["OperationImpact"]["required"])
    assert _shape(body) == _shape(expected)
    assert body["data"]["code"] == expected["data"]["code"]


@pytest.mark.parametrize("name", PREVIEWS)
def test_SoARotaDoContratoCasaComOCaminho(
    integ: IntegrationContext, contract: dict[str, Any], name: str
) -> None:
    """Nenhuma rota com parametro, como `/{property_id}`, captura a consulta previa."""

    preview = PREVIEWS[name]
    documented = contract["paths"][preview.contract_path]["get"]
    path = _path(name, OPERATIONS[name](integ).path)

    matching = [
        route.operation_id
        for router in ROUTERS
        for route in router.routes
        if "GET" in route.methods and route.path_regex.match(path)
    ]

    assert documented["operationId"] == preview.operation_id
    assert matching == [preview.operation_id]


@pytest.mark.parametrize("name", PREVIEWS)
def test_OsStatusConferidosSaoOsDoContrato(contract: dict[str, Any], name: str) -> None:
    expected = {"200", "400", "401", "403", "503"}
    if name != "replacePropertyTypeSectors":
        expected |= {"404", "409"}

    operation = contract["paths"][PREVIEWS[name].contract_path]["get"]
    assert_matches_contract(expected, operation["responses"], operation, name)
