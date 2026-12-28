"""Impedimentos da inativacao do cargo (SPEC-010, T021; cenario 1.3, FR-003)."""

from __future__ import annotations

from structure_integration_support import IntegrationContext


def _job_title_with_tree(integ: IntegrationContext) -> str:
    """Gerente com dois cargos logo abaixo, um deles inativo, e um no segundo nivel."""

    manager, analyst, assistant, trainee = (
        integ.create_job_title(name)["id"]
        for name in ("Gerente", "Analista", "Assistente", "Estagiário")
    )
    for job_title_id, parent_id in ((analyst, manager), (assistant, manager), (trainee, analyst)):
        response = integ.client.put(
            f"/api/v1/job-titles/{job_title_id}/parent",
            json={"parentJobTitleId": parent_id},
            headers=integ.headers,
        )
        assert response.status_code == 200, response.text
    assert integ.inactivate_job_title(assistant).status_code == 200

    return manager


def _status(integ: IntegrationContext, job_title_id: str) -> str:
    response = integ.client.get(f"/api/v1/job-titles/{job_title_id}", headers=integ.headers)
    return response.json()["data"]["status"]


def test_CargoComOcupantesRetorna409ComOsConvitesEOsInferioresNosEfeitos(
    integ: IntegrationContext,
) -> None:
    """Cenario 1.3: `subordinatesCount` conta so os diretamente abaixo, ativos ou nao (D7)."""

    manager = _job_title_with_tree(integ)
    integ.users.structure_counts[(None, manager)] = (15, 1)

    response = integ.inactivate_job_title(manager)

    assert response.status_code == 409
    assert response.json()["error"] == {
        "code": "JOB_TITLE_HAS_LINKED_USERS",
        "message": "O cargo possui ocupantes ativos.",
        "details": {
            "linkedUsersCount": 15,
            "effects": {"pendingInvitationsCount": 1, "subordinatesCount": 2},
        },
    }
    assert _status(integ, manager) == "active"


def test_CargoSemOcupantesComConvitesECargosDeBaixoEInativado(
    integ: IntegrationContext,
) -> None:
    """Cenario 1.3: convites e cargos inferiores ativos nao impedem (ADR-052)."""

    manager = _job_title_with_tree(integ)
    integ.users.structure_counts[(None, manager)] = (0, 2)

    response = integ.inactivate_job_title(manager)

    assert response.status_code == 200, response.text
    assert _status(integ, manager) == "inactive"
