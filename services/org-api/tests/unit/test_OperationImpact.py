"""Avaliacao das operacoes de inativacao e de retirada (SPEC-010, T017; data-model.md)."""

from __future__ import annotations

import pytest

from org_api.domain.operation_impact import OperationImpact, impact_details


def test_ComImpedimentoTrazOCodigoEOsDetalhesDoConflito() -> None:
    impact = OperationImpact.assess(
        code="JOB_TITLE_HAS_LINKED_USERS",
        blocked=True,
        blocking={"linkedUsersCount": 4},
        effects={"pendingInvitationsCount": 2, "subordinatesCount": 0},
    )

    assert impact.blocked is True
    assert impact.code == "JOB_TITLE_HAS_LINKED_USERS"
    assert impact.details == {
        "linkedUsersCount": 4,
        "effects": {"pendingInvitationsCount": 2, "subordinatesCount": 0},
    }


def test_SemImpedimentoOCodigoENuloEAsContagensZeradasAparecem() -> None:
    impact = OperationImpact.assess(
        code="PROPERTY_HAS_LINKED_USERS",
        blocked=False,
        blocking={"linkedUsersCount": 0},
        effects={"pendingInvitationsCount": 0},
    )

    assert (impact.blocked, impact.code) == (False, None)
    assert impact.details == {
        "linkedUsersCount": 0,
        "effects": {"pendingInvitationsCount": 0},
    }


def test_SemEfeitosOsDetalhesNaoTrazemEffects() -> None:
    # A exclusao do cargo nao informa efeito (data-model.md).
    assert impact_details({"sectorsCount": 2, "linkedUsersCount": 0}) == {
        "sectorsCount": 2,
        "linkedUsersCount": 0,
    }


@pytest.mark.parametrize(("blocked", "code"), [(True, None), (False, "JOB_TITLE_IN_USE")])
def test_OCodigoExisteSeESomenteSeHaImpedimento(blocked: bool, code: str | None) -> None:
    with pytest.raises(ValueError, match="impedimento"):
        OperationImpact(blocked=blocked, code=code, details={})
