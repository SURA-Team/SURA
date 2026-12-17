"""`collaboratorsCount` dos setores e `getSectorPresenceRanking` (TASK-ORG-026).

Os primeiros testes usam o contador simulado do `property_contract_support`. Os que citam
o Servico de Usuarios usam a ligacao real do `org-api` (cliente HTTP, retentativa e
circuit breaker) com o servico simulado no transporte, conforme `countSectorUserLinks`.
Pelo ADR-021, a verificacao contra o servico real fica descrita no pull request.

Com o Servico de Usuarios fora do ar, `collaboratorsCount` vem null, e o ranking com
`metric=collaborators` traz `value` e `max` null (decisao de Eduardo Kipper em 2026-10-22).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from property_contract_support import SCOPED_TOKEN, ContractContext
from structure_integration_support import IntegrationContext

from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType

RANKING = "/api/v1/sectors/presence-ranking"


def _create(api: ContractContext, name: str) -> str:
    response = api.client.post(
        "/api/v1/sectors", json={"name": name, "type": "operational"}, headers=api.headers()
    )
    assert response.status_code == 201, response.text
    assert response.json()["data"]["collaboratorsCount"] == 0
    return response.json()["data"]["id"]


def _inactivate(api: ContractContext, sector_id: str) -> None:
    etag = api.client.get(f"/api/v1/sectors/{sector_id}", headers=api.headers()).headers["ETag"]
    response = api.client.post(
        f"/api/v1/sectors/{sector_id}/inactivate", headers={**api.headers(), "If-Match": etag}
    )
    assert response.status_code == 200, response.text


def _assert_ranking_shape(body: dict[str, Any]) -> None:
    """Formato da resposta 200 de `getSectorPresenceRanking`, com `additionalProperties`."""

    assert body.keys() == {"success", "data"}
    assert body["success"] is True
    assert body["data"].keys() == {"metric", "items", "max"}
    for item in body["data"]["items"]:
        assert item.keys() == {"id", "name", "presence", "value"}


def test_ListagemEDetalheTrazemCollaboratorsCount(api: ContractContext) -> None:
    reception = _create(api, "Recepção")
    api.sector_collaborators.counts = {reception: 12}

    listed = api.client.get("/api/v1/sectors", headers=api.headers())
    detail = api.client.get(f"/api/v1/sectors/{reception}", headers=api.headers())

    assert listed.json()["data"]["items"][0]["collaboratorsCount"] == 12
    assert detail.json()["data"]["collaboratorsCount"] == 12


def test_ServicoDeUsuariosForaDoArDevolveCollaboratorsCountNull(api: ContractContext) -> None:
    reception = _create(api, "Recepção")
    api.sector_collaborators.available = False

    listed = api.client.get("/api/v1/sectors", headers=api.headers())
    detail = api.client.get(f"/api/v1/sectors/{reception}", headers=api.headers())

    assert listed.status_code == 200
    assert listed.json()["data"]["items"][0]["collaboratorsCount"] is None
    assert detail.status_code == 200
    assert detail.json()["data"]["collaboratorsCount"] is None


def test_RelatorioTrazAMesmaContagemNaColunaColaboradores(api: ContractContext) -> None:
    reception = _create(api, "Recepção")
    api.sector_collaborators.counts = {reception: 12}

    response = api.client.get("/api/v1/sectors/report", headers=api.headers())

    lines = response.content.decode("utf-8-sig").split("\r\n")
    assert lines[1] == "Recepção;Operacional;;0;12;Ativo"


def test_RankingSemMetricaOrdenaPorPropriedadesSoComAtivos(api: ContractContext) -> None:
    reception = _create(api, "Recepção")
    kitchen = _create(api, "Cozinha")
    old = _create(api, "Antigo")
    _inactivate(api, old)
    api.create(name="Hotel Centro", document="46905193000120")
    api.create(name="Hotel Praia", document="11222333000181")
    api.type_sectors.replace(PropertyType.HOTEL, (kitchen,), 1, NO_HISTORY)
    api.type_sectors.replace(PropertyType.HEADQUARTERS, (reception,), 1, NO_HISTORY)

    response = api.client.get(RANKING, headers=api.headers())

    assert response.status_code == 200, response.text
    body = response.json()
    _assert_ranking_shape(body)
    assert body["data"] == {
        "metric": "properties",
        "items": [
            {"id": kitchen, "name": "Cozinha", "presence": ["hotels"], "value": 2},
            {"id": reception, "name": "Recepção", "presence": ["headquarters"], "value": 0},
        ],
        "max": 2,
    }


def test_RankingDeColaboradoresOrdenaPelaContagemELimitCorta(api: ContractContext) -> None:
    reception = _create(api, "Recepção")
    kitchen = _create(api, "Cozinha")
    events = _create(api, "Eventos")
    api.sector_collaborators.counts = {reception: 40, kitchen: 7, events: 15}

    response = api.client.get(
        RANKING, params={"metric": "collaborators", "limit": 2}, headers=api.headers()
    )

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["metric"] == "collaborators"
    assert [(item["id"], item["value"]) for item in data["items"]] == [
        (reception, 40),
        (events, 15),
    ]
    assert data["max"] == 40


def test_RankingDeColaboradoresComServicoDeUsuariosForaDoArTrazValueNull(
    api: ContractContext,
) -> None:
    _create(api, "Recepção")
    _create(api, "Cozinha")
    api.sector_collaborators.available = False

    response = api.client.get(RANKING, params={"metric": "collaborators"}, headers=api.headers())

    assert response.status_code == 200
    body = response.json()
    _assert_ranking_shape(body)
    assert [(item["name"], item["value"]) for item in body["data"]["items"]] == [
        ("Cozinha", None),
        ("Recepção", None),
    ]
    assert body["data"]["max"] is None


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({"metric": "jobTitles"}, "metric"),
        ({"limit": "0"}, "limit"),
        ({"limit": "dez"}, "limit"),
        ({"page": "1"}, "page"),
    ],
)
def test_RankingComParametroInvalidoRetorna400(
    api: ContractContext, params: dict[str, str], field: str
) -> None:
    response = api.client.get(RANKING, params=params, headers=api.headers())

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": field}


def test_RankingSemLeituraDeSetoresRetorna403(api: ContractContext) -> None:
    response = api.client.get(RANKING, headers=api.headers(SCOPED_TOKEN))

    assert response.status_code == 403


def test_RankingSemTokenRetorna401(api: ContractContext) -> None:
    assert api.client.get(RANKING).status_code == 401


def _property(integ: IntegrationContext, property_id: str, property_type: PropertyType) -> None:
    now = datetime(2026, 10, 22, tzinfo=UTC)
    integ.properties.save(
        Property(
            property_id=property_id,
            code=f"PRO-{property_id}",
            data=PropertyData(
                name=f"Propriedade {property_id}",
                document=f"1111111100{len(integ.properties.list_by_type(property_type)):04d}",
                type=property_type,
                status=PropertyStatus.ACTIVE,
                state_code="PR",
                city="Curitiba",
                zip_code="80000100",
                address_line="Rua A, 1",
            ),
            created_at=now,
            updated_at=now,
        ), NO_HISTORY
    )


def test_ServicoDeUsuariosSomaAContagemDoSetorEmTodasAsPropriedades(
    integ: IntegrationContext,
) -> None:
    reception = integ.create_sector("Recepção")["id"]
    _property(integ, "hotel-1", PropertyType.HOTEL)
    _property(integ, "sede-1", PropertyType.HEADQUARTERS)
    integ.users.counts = {(reception, "hotel-1"): (10, 3), (reception, "sede-1"): (2, 0)}

    detail = integ.get_sector(reception)
    listed = integ.client.get("/api/v1/sectors", headers=integ.headers)
    ranking = integ.client.get(
        RANKING, params={"metric": "collaborators"}, headers=integ.headers
    )

    assert detail.json()["data"]["collaboratorsCount"] == 12
    assert listed.json()["data"]["items"][0]["collaboratorsCount"] == 12
    assert ranking.json()["data"]["items"][0]["value"] == 12
    request = integ.users.requests[-1]
    assert request.url.path == "/api/v1/users/sector-link-counts"
    assert request.headers["Authorization"] == "Bearer token-admin"


def test_ServicoDeUsuariosForaDoArDaNullEAbreOCircuito(integ: IntegrationContext) -> None:
    reception = integ.create_sector("Recepção")["id"]
    _property(integ, "hotel-1", PropertyType.HOTEL)
    integ.users.down = True

    for _ in range(2):
        response = integ.get_sector(reception)
        assert response.status_code == 200
        assert response.json()["data"]["collaboratorsCount"] is None
    calls = len(integ.users.requests)

    listed = integ.client.get("/api/v1/sectors", headers=integ.headers)

    # Circuito aberto depois das falhas seguidas: o Servico de Usuarios nao e chamado.
    assert listed.status_code == 200
    assert listed.json()["data"]["items"][0]["collaboratorsCount"] is None
    assert len(integ.users.requests) == calls


def test_RelatorioComServicoDeUsuariosForaDoArDeixaColaboradoresVazio(
    api: ContractContext,
) -> None:
    # SPEC-006, história 5 (caso de borda; D3): o relatório sai, só sem a contagem.
    _create(api, "Recepção")
    api.sector_collaborators.available = False

    response = api.client.get("/api/v1/sectors/report", headers=api.headers())

    assert response.status_code == 200
    lines = response.content.decode("utf-8-sig").split("\r\n")
    assert lines[0] == "Setor;Tipo;Presença;Propriedades;Colaboradores;Status"
    assert lines[1] == "Recepção;Operacional;;0;;Ativo"
