"""Impedimentos da inativacao do setor (SPEC-010, T020; cenario 1.2, FR-002 e FR-008)."""

from __future__ import annotations

from structure_integration_support import IntegrationContext


def _sector_with_job_titles(integ: IntegrationContext) -> str:
    """Setor com dois cargos na lista, um deles inativo, sete usuarios e tres convites."""

    sector_id = integ.create_sector()["id"]
    active = integ.create_job_title("Recepcionista")["id"]
    inactive = integ.create_job_title("Concierge")["id"]
    assert integ.replace_sector_job_titles(sector_id, [active, inactive]).status_code == 200
    assert integ.inactivate_job_title(inactive).status_code == 200
    integ.users.structure_counts[(sector_id, None)] = (7, 3)

    return sector_id


def test_SetorEmTiposDePropriedadeRetorna409ComOsConvitesEOsCargosNosEfeitos(
    integ: IntegrationContext,
) -> None:
    """Cenario 1.2: `removedJobTitlesCount` conta a lista inteira, com o cargo inativo (D8)."""

    sector_id = _sector_with_job_titles(integ)
    assert integ.replace_type_sectors("hotel", [sector_id]).status_code == 200
    assert integ.replace_type_sectors("headquarters", [sector_id]).status_code == 200

    response = integ.inactivate_sector(sector_id)

    assert response.status_code == 409
    assert response.json()["error"] == {
        "code": "SECTOR_HAS_LINKED_USERS",
        "message": "O setor possui vínculos ativos.",
        "details": {
            "propertyTypes": ["hotel", "headquarters"],
            "effects": {"pendingInvitationsCount": 3, "removedJobTitlesCount": 2},
        },
    }
    after = integ.get_sector(sector_id)
    assert after.json()["data"]["status"] == "active"
    assert after.headers["ETag"] == '"v1"'
    assert len(integ.get_sector_job_titles(sector_id).json()["data"]["jobTitles"]) == 2


def test_UsuariosConvitesECargosDoSetorNaoImpedemAInativacao(integ: IntegrationContext) -> None:
    """Cenario 1.2: as responsabilidades nem sao contadas (ADR-052)."""

    sector_id = _sector_with_job_titles(integ)

    response = integ.inactivate_sector(sector_id)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["status"] == "inactive"
