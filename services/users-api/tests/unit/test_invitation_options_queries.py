"""Caso de uso de `getInvitationOptions` (SPEC-019, T025)."""

from __future__ import annotations

import pytest
from structure_options_queries_support import build_queries

from users_api.application.errors import PermissionDeniedError
from users_api.domain.permissions import (
    INVITATIONS_CREATE,
    USERS_READ,
    GrantedPermission,
    Principal,
)


def _shape(options) -> dict:
    return {p.id: {s.id: [j.id for j in s.job_titles] for s in p.sectors} for p in options.properties}


def test_ComEscopoLeOVinculoDeQuemConvidaECortaOsCargos() -> None:
    queries, calls = build_queries()
    principal = Principal((GrantedPermission(INVITATIONS_CREATE, "property"),), user_id="gerente")

    options = queries.invitation_options(principal, "corr-1")

    assert calls.log == ["link:gerente", "structure"]
    assert _shape(options) == {"p-1": {"s-rec": ["c-rec"]}}
    assert options.fixed_property_id == "p-1"


def test_SemEscopoNaoLeOVinculoENaoCortaOsCargos() -> None:
    queries, calls = build_queries()
    principal = Principal((GrantedPermission(INVITATIONS_CREATE),), user_id="gerente")

    options = queries.invitation_options(principal, None)

    assert calls.log == ["structure"]
    assert _shape(options) == {"p-1": {"s-rec": ["c-ger", "c-rec"]}}


def test_ExigeUsersInvitationsCreate() -> None:
    queries, calls = build_queries()
    principal = Principal((GrantedPermission(USERS_READ),), user_id="gerente")

    with pytest.raises(PermissionDeniedError):
        queries.invitation_options(principal, None)

    assert calls.log == []
