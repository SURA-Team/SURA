"""Integracao entre setores, tipos de propriedade e cargos no `org-api` (TASK-ORG-015).

Os testes usam a ligacao real dos servicos: so a Auth API, a auditoria e os
repositorios sao substituidos (veja `structure_integration_support`).
"""

from __future__ import annotations

from structure_integration_support import IntegrationContext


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


def test_SetorRepetidoNoVinculoEGravadoUmaUnicaVez(integ: IntegrationContext) -> None:
    sector = integ.create_sector()

    response = integ.replace_type_sectors("headquarters", [sector["id"], sector["id"]])

    assert response.status_code == 200, response.text
    assert [item["id"] for item in response.json()["data"]["sectors"]] == [sector["id"]]
