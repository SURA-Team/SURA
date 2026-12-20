"""Contrato HTTP de getSector, updateSector e inactivateSector e criterios de aceite da
TASK-ORG-009 (FEAT-ORG-003, ADR-017)."""

from __future__ import annotations

from typing import Any

import pytest
from property_contract_support import READER_TOKEN, ContractContext

from org_api.application.ports.sector_link_inspector import SectorBlockingLinks
from org_api.domain.audit import AuditAction

SECTOR_REQUIRED_FIELDS = {
    "id",
    "name",
    "type",
    "presence",
    "propertiesCount",
    "collaboratorsCount",
    "status",
}


def _create(api: ContractContext, name: str = "Recepção") -> dict[str, Any]:
    response = api.client.post(
        "/api/v1/sectors",
        json={"name": name, "type": "operational"},
        headers=api.headers(),
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


def _get(api: ContractContext, sector_id: str):
    return api.client.get(f"/api/v1/sectors/{sector_id}", headers=api.headers())


def _put(api: ContractContext, sector_id: str, if_match: str | None, **body: Any):
    headers = api.headers()
    if if_match is not None:
        headers["If-Match"] = if_match
    return api.client.put(
        f"/api/v1/sectors/{sector_id}",
        json={"name": "Recepção e Concierge", "type": "operational", **body},
        headers=headers,
    )


def _inactivate(api: ContractContext, sector_id: str, if_match: str | None):
    headers = api.headers()
    if if_match is not None:
        headers["If-Match"] = if_match
    return api.client.post(f"/api/v1/sectors/{sector_id}/inactivate", headers=headers)


def test_DetalheDevolveOSetorComETagEPresenca(api: ContractContext) -> None:
    created = _create(api)

    response = _get(api, created["id"])

    assert response.status_code == 200
    assert response.headers["ETag"] == '"v1"'
    data = response.json()["data"]
    assert SECTOR_REQUIRED_FIELDS <= data.keys()
    assert data["presence"] == []
    assert data["propertiesCount"] == 0
    assert "jobTitles" not in data


def test_DetalheDeSetorInexistenteRetorna404(api: ContractContext) -> None:
    response = _get(api, "sector-inexistente")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "SECTOR_NOT_FOUND"


def test_EdicaoComIfMatchAtualAtualizaEDevolveONovoETag(api: ContractContext) -> None:
    created = _create(api)

    response = _put(api, created["id"], '"v1"', type="support")

    assert response.status_code == 200
    assert response.headers["ETag"] == '"v2"'
    data = response.json()["data"]
    assert (data["name"], data["type"], data["status"]) == (
        "Recepção e Concierge",
        "support",
        "active",
    )
    assert _get(api, created["id"]).json()["data"]["name"] == "Recepção e Concierge"


def test_EdicaoSemIfMatchRetorna428(api: ContractContext) -> None:
    created = _create(api)

    response = _put(api, created["id"], None)

    assert response.status_code == 428
    assert response.json()["error"]["code"] == "PRECONDITION_REQUIRED"
    assert _get(api, created["id"]).json()["data"]["name"] == "Recepção"


@pytest.mark.parametrize("if_match", ['"v2"', "v1", '"1"', "*", 'W/"v1"'])
def test_EdicaoComIfMatchDesatualizadoOuInvalidoRetorna412(
    api: ContractContext,
    if_match: str,
) -> None:
    created = _create(api)

    response = _put(api, created["id"], if_match)

    assert response.status_code == 412
    assert response.json()["error"]["code"] == "PRECONDITION_FAILED"
    assert _get(api, created["id"]).json()["data"]["name"] == "Recepção"


def test_DuasEdicoesAPartirDaMesmaLeituraSoAPrimeiraPassa(api: ContractContext) -> None:
    created = _create(api)
    etag = _get(api, created["id"]).headers["ETag"]

    first = _put(api, created["id"], etag, name="Reservas")
    second = _put(api, created["id"], etag, name="Governança")

    assert first.status_code == 200
    assert second.status_code == 412
    assert _get(api, created["id"]).json()["data"]["name"] == "Reservas"


def test_EdicaoComNomeDeOutroSetorRetorna409(api: ContractContext) -> None:
    created = _create(api)
    _create(api, name="Reservas")

    response = _put(api, created["id"], '"v1"', name="RESERVAS")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "SECTOR_ALREADY_EXISTS"


@pytest.mark.parametrize("field", ["presence", "status", "jobTitleIds", "propertiesCount"])
def test_EdicaoComCampoForaDoSchemaRetorna400(api: ContractContext, field: str) -> None:
    created = _create(api)

    response = _put(api, created["id"], '"v1"', **{field: []})

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": field}


def test_EdicaoDeSetorInexistenteRetorna404(api: ContractContext) -> None:
    response = _put(api, "sector-inexistente", '"v1"')

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "SECTOR_NOT_FOUND"


def test_InativacaoInativaOSetorEDevolveONovoETag(api: ContractContext) -> None:
    created = _create(api)

    response = _inactivate(api, created["id"], '"v1"')

    assert response.status_code == 200
    assert response.headers["ETag"] == '"v2"'
    assert response.json()["data"]["status"] == "inactive"
    assert _get(api, created["id"]).json()["data"]["status"] == "inactive"


def test_InativacaoDeSetorComVinculoAtivoRetorna409(api: ContractContext) -> None:
    created = _create(api)
    api.sector_links.links[created["id"]] = SectorBlockingLinks(
        property_types=("hotel",),
        linked_users_count=700,
        pending_invitations_count=3,
        job_titles_count=5,
    )
    response = _inactivate(api, created["id"], '"v1"')

    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "SECTOR_HAS_LINKED_USERS"
    assert error["details"] == {
        "propertyTypes": ["hotel"],
        "effects": {"pendingInvitationsCount": 3, "removedJobTitlesCount": 5},
    }
    assert _get(api, created["id"]).json()["data"]["status"] == "active"


def test_InativacaoDeSetorJaInativoRetorna409(api: ContractContext) -> None:
    created = _create(api)
    _inactivate(api, created["id"], '"v1"')

    response = _inactivate(api, created["id"], '"v2"')

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "SECTOR_ALREADY_INACTIVE"


def test_InativacaoSemIfMatchRetorna428EComIfMatchDesatualizado412(
    api: ContractContext,
) -> None:
    created = _create(api)

    missing = _inactivate(api, created["id"], None)
    stale = _inactivate(api, created["id"], '"v9"')

    assert (missing.status_code, missing.json()["error"]["code"]) == (
        428,
        "PRECONDITION_REQUIRED",
    )
    assert (stale.status_code, stale.json()["error"]["code"]) == (412, "PRECONDITION_FAILED")
    assert _get(api, created["id"]).json()["data"]["status"] == "active"


def test_SetorInativoSaiDaListagemESegueNoDetalhe(api: ContractContext) -> None:
    created = _create(api)
    _create(api, name="Reservas")
    _inactivate(api, created["id"], '"v1"')

    listing = api.client.get("/api/v1/sectors", headers=api.headers())

    assert [item["name"] for item in listing.json()["data"]["items"]] == ["Reservas"]
    assert _get(api, created["id"]).status_code == 200


def test_CadastroEdicaoEInativacaoGeramEventoDeAuditoria(api: ContractContext) -> None:
    created = _create(api)
    _put(api, created["id"], '"v1"')
    _inactivate(api, created["id"], '"v2"')

    events = [event for event in api.audit.list_events() if event.resource_type == "sector"]

    assert [event.action for event in events] == [
        AuditAction.SECTOR_CREATED,
        AuditAction.SECTOR_UPDATED,
        AuditAction.SECTOR_INACTIVATED,
    ]
    assert {event.resource_id for event in events} == {created["id"]}
    assert {event.user_id for event in events} == {"admin-1"}


@pytest.mark.parametrize(
    ("method", "path_suffix", "json"),
    [
        ("put", "", {"name": "Reservas", "type": "operational"}),
        ("post", "/inactivate", None),
    ],
    ids=["edicao", "inativacao"],
)
def test_EdicaoEInativacaoSemPermissaoRetornam403(
    api: ContractContext,
    method: str,
    path_suffix: str,
    json: dict[str, Any] | None,
) -> None:
    created = _create(api)

    response = api.client.request(
        method.upper(),
        f"/api/v1/sectors/{created['id']}{path_suffix}",
        json=json,
        headers={**api.headers(READER_TOKEN), "If-Match": '"v1"'},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert response.json()["error"]["details"] == {
        "requiredPermission": "structures.sectors.update"
    }


def test_ListagemComPageSizeAcimaDoMaximoRetorna400(api: ContractContext) -> None:
    response = api.client.get("/api/v1/sectors?pageSize=101", headers=api.headers())

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "pageSize"}


def test_Cenario34_AInativacaoNaoDevolveAsResponsabilidades(api: ContractContext) -> None:
    """SPEC-010, FR-008: a resposta traz so o setor e os efeitos do contrato."""

    created = _create(api)

    response = _inactivate(api, created["id"], '"v1"')

    assert response.status_code == 200
    body = response.json()
    assert "activeResponsibilitiesCount" not in response.text
    assert body.keys() == {"success", "data", "effects"}
    assert body["data"].keys() == _get(api, created["id"]).json()["data"].keys()
    assert body["effects"] == {"cancelledInvitationsCount": 0}
