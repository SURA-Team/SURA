"""Servico de Usuarios fora do ar nas seis operacoes (SPEC-010, T026; cenario 1.9, FR-007)."""

from __future__ import annotations

import pytest
from inactivation_blocks_support import OPERATIONS, request, save_property
from structure_integration_support import IntegrationContext


@pytest.mark.parametrize("name", OPERATIONS)
def test_SemServicoDeUsuariosRetorna503ENadaEGravado(
    integ: IntegrationContext, name: str
) -> None:
    """Cenario 1.9."""

    operation = OPERATIONS[name](integ)
    before = operation.state()
    events = len(integ.audit.list_events())
    integ.users.down = True

    response = request(integ, operation, operation.etag)

    assert response.status_code == 503, response.text
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert operation.state() == before
    assert len(integ.audit.list_events()) == events


@pytest.mark.parametrize("name", OPERATIONS)
def test_ComImpedimentoLocalAindaRetorna503(integ: IntegrationContext, name: str) -> None:
    """Cenario 1.9: sem as contagens, a recusa nao sai incompleta; vale o 503 (FR-007)."""

    operation = OPERATIONS[name](integ)
    operation.block()
    before = operation.state()
    integ.users.status_code = 500

    response = request(integ, operation, operation.etag)

    assert response.status_code == 503, response.text
    assert operation.state() == before


def test_AcrescentarSetoresAoTipoNaoDependeDoServicoDeUsuarios(
    integ: IntegrationContext,
) -> None:
    """Cenario 1.9 (D10)."""

    save_property(integ)
    reception = integ.create_sector("Recepção")["id"]
    kitchen = integ.create_sector("Cozinha")["id"]
    assert integ.replace_type_sectors("hotel", [reception]).status_code == 200
    integ.users.requests.clear()
    integ.users.down = True

    response = integ.replace_type_sectors("hotel", [kitchen, reception])

    assert response.status_code == 200, response.text
    assert [item["id"] for item in response.json()["data"]["sectors"]] == [kitchen, reception]
    assert integ.users.requests == []


def test_AcrescentarCargosAoSetorNaoDependeDoServicoDeUsuarios(
    integ: IntegrationContext,
) -> None:
    """Cenario 1.9 (D10)."""

    sector = integ.create_sector()["id"]
    first = integ.create_job_title("Recepcionista")["id"]
    second = integ.create_job_title("Concierge")["id"]
    assert integ.replace_sector_job_titles(sector, [first]).status_code == 200
    integ.users.requests.clear()
    integ.users.down = True

    response = integ.replace_sector_job_titles(sector, [second, first])

    assert response.status_code == 200, response.text
    assert [item["id"] for item in response.json()["data"]["jobTitles"]] == [second, first]
    assert integ.users.requests == []
