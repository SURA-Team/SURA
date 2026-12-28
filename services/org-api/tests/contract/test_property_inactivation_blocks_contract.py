"""Impedimentos da inativacao da propriedade (SPEC-010, T019; cenario 1.1, FR-001)."""

from __future__ import annotations

from inactivation_blocks_support import inactivate_property, save_property
from structure_integration_support import IntegrationContext


def test_PropriedadeComColaboradoresRetorna409ComOsConvitesNosEfeitos(
    integ: IntegrationContext,
) -> None:
    """Cenario 1.1."""

    property_id = save_property(integ)
    integ.users.property_counts[property_id] = (120, 3)

    response = inactivate_property(integ, property_id)

    assert response.status_code == 409
    assert response.json() == {
        "success": False,
        "error": {
            "code": "PROPERTY_HAS_LINKED_USERS",
            "message": "A propriedade possui colaboradores vinculados.",
            "details": {"linkedUsersCount": 120, "effects": {"pendingInvitationsCount": 3}},
        },
    }
    detail = integ.client.get(f"/api/v1/properties/{property_id}", headers=integ.headers)
    assert detail.headers["ETag"] == '"v1"'
    assert detail.json()["data"]["status"] == "active"


def test_ConvitesPendentesNaoImpedemAInativacao(integ: IntegrationContext) -> None:
    """Cenario 1.1 e FR-001: so os usuarios com vinculo ativo impedem."""

    property_id = save_property(integ)
    integ.users.property_counts[property_id] = (0, 3)

    response = inactivate_property(integ, property_id)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["status"] == "inactive"
