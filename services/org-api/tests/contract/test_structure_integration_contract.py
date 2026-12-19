"""Integracao entre setores, tipos de propriedade e cargos no `org-api` (TASK-ORG-015).

Os testes usam a ligacao real dos servicos: so a Auth API, a auditoria e os
repositorios sao substituidos (veja `structure_integration_support`).
"""

from __future__ import annotations

from datetime import UTC, datetime

from structure_integration_support import IntegrationContext

from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType


def test_VinculoPorTipoAceitaSetorAtivoCadastrado(integ: IntegrationContext) -> None:
    sector = integ.create_sector()

    response = integ.replace_type_sectors("hotel", [sector["id"]])

    assert response.status_code == 200, response.text
    assert response.json()["data"]["sectors"] == [{"id": sector["id"], "name": "Recepção"}]


def test_VinculoPorTipoRecusaSetorInexistente(integ: IntegrationContext) -> None:
    response = integ.replace_type_sectors("hotel", ["sector-que-nao-existe"])

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": "sectorIds"}


def test_VinculoPorTipoRecusaSetorInativo(integ: IntegrationContext) -> None:
    sector = integ.create_sector()
    assert integ.inactivate_sector(sector["id"]).status_code == 200

    response = integ.replace_type_sectors("hotel", [sector["id"]])

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "sectorIds"}


def test_LeituraDoVinculoMostraSetorVinculadoQueFicouInativo(integ: IntegrationContext) -> None:
    """Um setor vinculado e inativado por fora (alteracao direta no banco) continua na
    lista; reenviar a lista recebida responde 400, em vez de retirar o vinculo calado."""

    sector = integ.create_sector()
    assert integ.replace_type_sectors("hotel", [sector["id"]]).status_code == 200
    stored = integ.sectors.get_by_id(sector["id"])
    integ.sectors.save(stored.inactivated(stored.updated_at), NO_HISTORY)  # type: ignore[union-attr]

    listed = integ.client.get("/api/v1/property-types/hotel/sectors", headers=integ.headers)

    assert listed.json()["data"]["sectors"] == [{"id": sector["id"], "name": "Recepção"}]
    resent = integ.replace_type_sectors("hotel", [sector["id"]])
    assert resent.status_code == 400
    assert resent.json()["error"]["details"] == {"field": "sectorIds"}


def test_SetorRepetidoNoVinculoEGravadoUmaUnicaVez(integ: IntegrationContext) -> None:
    sector = integ.create_sector()

    response = integ.replace_type_sectors("headquarters", [sector["id"], sector["id"]])

    assert response.status_code == 200, response.text
    assert [item["id"] for item in response.json()["data"]["sectors"]] == [sector["id"]]


def _hotel(integ: IntegrationContext, property_id: str, *, inactive: bool = False) -> None:
    """Grava uma propriedade direto no repositorio: o cadastro de propriedades nao e o
    assunto destes testes."""

    now = datetime(2026, 10, 20, tzinfo=UTC)
    integ.properties.save(
        Property(
            property_id=property_id,
            code=f"PRO-{property_id}",
            data=PropertyData(
                name=f"Hotel {property_id}",
                document=f"1111111100{len(property_id):02d}{property_id[-2:]:0>2}",
                type=PropertyType.HOTEL,
                status=PropertyStatus.INACTIVE if inactive else PropertyStatus.ACTIVE,
                state_code="PR",
                city="Curitiba",
                zip_code="80000100",
                address_line="Rua A, 1",
            ),
            created_at=now,
            updated_at=now,
        ), NO_HISTORY
    )


def test_DetalheDoSetorDerivaPresencaEContagemDosVinculos(integ: IntegrationContext) -> None:
    sector = integ.create_sector()
    _hotel(integ, "p1")
    _hotel(integ, "p2")
    _hotel(integ, "p3", inactive=True)

    assert integ.replace_type_sectors("hotel", [sector["id"]]).status_code == 200
    linked = integ.get_sector(sector["id"]).json()["data"]

    assert linked["presence"] == ["hotels"]
    assert linked["propertiesCount"] == 2


def test_RetirarOUltimoVinculoDeixaPresencaVazia(integ: IntegrationContext) -> None:
    sector = integ.create_sector()
    _hotel(integ, "p1")
    assert integ.replace_type_sectors("hotel", [sector["id"]]).status_code == 200

    assert integ.replace_type_sectors("hotel", []).status_code == 200
    unlinked = integ.get_sector(sector["id"]).json()["data"]

    assert unlinked["presence"] == []
    assert unlinked["propertiesCount"] == 0


def test_SetorNosDoisTiposTemPresencaDupla(integ: IntegrationContext) -> None:
    sector = integ.create_sector()
    assert integ.replace_type_sectors("hotel", [sector["id"]]).status_code == 200
    assert integ.replace_type_sectors("headquarters", [sector["id"]]).status_code == 200

    data = integ.get_sector(sector["id"]).json()["data"]

    assert data["presence"] == ["hotels", "headquarters"]


def test_ListagemDeSetoresTrazAPresencaDerivada(integ: IntegrationContext) -> None:
    linked = integ.create_sector("Recepção")
    integ.create_sector("Financeiro")
    _hotel(integ, "p1")
    assert integ.replace_type_sectors("hotel", [linked["id"]]).status_code == 200

    items = integ.client.get("/api/v1/sectors", headers=integ.headers).json()["data"]["items"]
    by_name = {item["name"]: item for item in items}

    assert by_name["Recepção"]["presence"] == ["hotels"]
    assert by_name["Recepção"]["propertiesCount"] == 1
    assert by_name["Financeiro"]["presence"] == []
    assert by_name["Financeiro"]["propertiesCount"] == 0


def test_InativacaoDeSetorVinculadoATipoRetorna409EOSetorContinuaAtivo(
    integ: IntegrationContext,
) -> None:
    sector = integ.create_sector()
    assert integ.replace_type_sectors("hotel", [sector["id"]]).status_code == 200
    etag = integ.get_sector(sector["id"]).headers["ETag"]
    # Contagem do Servico de Usuarios, pela ligacao real (SPEC-010, T016).
    integ.users.structure_counts[(sector["id"], None)] = (7, 3)

    response = integ.inactivate_sector(sector["id"])

    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "SECTOR_HAS_LINKED_USERS"
    assert error["details"] == {
        "propertyTypes": ["hotel"],
        "effects": {"pendingInvitationsCount": 3, "removedJobTitlesCount": 0},
    }
    after = integ.get_sector(sector["id"])
    assert after.json()["data"]["status"] == "active"
    assert after.headers["ETag"] == etag


def test_InativacaoDeSetorSemVinculoPassa(integ: IntegrationContext) -> None:
    sector = integ.create_sector()
    assert integ.replace_type_sectors("hotel", [sector["id"]]).status_code == 200
    assert integ.replace_type_sectors("hotel", []).status_code == 200

    response = integ.inactivate_sector(sector["id"])

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "inactive"


def test_InativacaoDoSetorMantemOsCargosDoSetorAtivos(integ: IntegrationContext) -> None:
    """A `RN-ORG-94`, que inativava os cargos do setor junto com ele, foi descontinuada.

    O cargo entra na lista de cargos do setor (TASK-ORG-010). O apoio do teste guarda essa
    relacao e implementa a inativacao em cascata de verdade (`SectorJobTitleCascade`): se
    ela voltar a ser chamada, o cargo fica inativo e o teste falha. A lista de cargos do
    setor fica vazia, com a versao seguinte, e a dos outros setores nao muda (SPEC-010,
    cenario 3.1).
    """

    job_title = integ.client.post(
        "/api/v1/job-titles", json={"name": "Recepcionista"}, headers=integ.headers
    ).json()["data"]
    sector = integ.create_sector()
    other = integ.create_sector("Reservas")
    for sector_id in (sector["id"], other["id"]):
        assert integ.replace_sector_job_titles(sector_id, [job_title["id"]]).status_code == 200

    assert integ.inactivate_sector(sector["id"]).status_code == 200

    after = integ.client.get(f"/api/v1/job-titles/{job_title['id']}", headers=integ.headers)
    assert after.json()["data"]["status"] == "active"
    emptied = integ.get_sector_job_titles(sector["id"])
    assert (emptied.json()["data"]["jobTitles"], emptied.headers["ETag"]) == ([], '"v3"')
    kept = integ.get_sector_job_titles(other["id"])
    assert [item["id"] for item in kept.json()["data"]["jobTitles"]] == [job_title["id"]]
    assert kept.headers["ETag"] == '"v2"'


def test_CascataDoTesteInativaOsCargosDoSetor(integ: IntegrationContext) -> None:
    """Garante que o teste acima detecta a cascata: chamada, ela inativa o cargo."""

    job_title = integ.client.post(
        "/api/v1/job-titles", json={"name": "Recepcionista"}, headers=integ.headers
    ).json()["data"]
    sector = integ.create_sector()
    assert integ.replace_sector_job_titles(sector["id"], [job_title["id"]]).status_code == 200

    assert integ.cascade.inactivate_by_sector(sector["id"]) == (job_title["id"],)

    after = integ.client.get(f"/api/v1/job-titles/{job_title['id']}", headers=integ.headers)
    assert after.json()["data"]["status"] == "inactive"


def test_OpcoesDoFormularioDeSetorTrazemSoOsTiposSemCargos(integ: IntegrationContext) -> None:
    """ADR-020: os cargos tem rota propria e nao aparecem nas opcoes do setor."""

    response = integ.client.get("/api/v1/sectors/form-options", headers=integ.headers)

    assert response.status_code == 200, response.text
    assert response.json() == {
        "success": True,
        "data": {
            "types": [
                {"label": "Operacional", "value": "operational"},
                {"label": "Administrativo", "value": "administrative"},
                {"label": "Suporte", "value": "support"},
            ]
        },
    }


def test_OpcoesDoFormularioRecusamParametroDesconhecido(integ: IntegrationContext) -> None:
    response = integ.client.get(
        "/api/v1/sectors/form-options?jobTitles=true", headers=integ.headers
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_PresencaNaEntradaDoCadastroEDaEdicaoRetorna400(integ: IntegrationContext) -> None:
    """Levado da TASK-ORG-002: `presence` e derivada e nunca aceita na entrada (ADR-017)."""

    created = integ.client.post(
        "/api/v1/sectors",
        json={"name": "Recepção", "type": "operational", "presence": ["hotels"]},
        headers=integ.headers,
    )
    sector = integ.create_sector("Financeiro")
    etag = integ.get_sector(sector["id"]).headers["ETag"]
    updated = integ.client.put(
        f"/api/v1/sectors/{sector['id']}",
        json={"name": "Financeiro", "type": "operational", "presence": ["hotels"]},
        headers={**integ.headers, "If-Match": etag},
    )

    for response in (created, updated):
        assert response.status_code == 400
        assert response.json()["error"]["details"] == {"field": "presence"}
