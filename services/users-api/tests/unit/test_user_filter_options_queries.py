"""Caso de uso de `getUserFilterOptions` (SPEC-019, T033)."""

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


def test_ComEscopoTodosOsCargosDoSetorNoAlcance() -> None:
    queries, calls = build_queries()
    principal = Principal((GrantedPermission(USERS_READ, "sector"),), user_id="gerente")

    options = queries.filter_options(principal, "corr-1")

    assert calls.log == ["link:gerente", "structure"]
    [prop] = options.properties
    assert [j.id for j in prop.sectors[0].job_titles] == ["c-ger", "c-rec"]
    assert (options.fixed_property_id, options.fixed_sector_id) == ("p-1", "s-rec")


def test_ExigeUsersUsersRead() -> None:
    queries, _ = build_queries()
    principal = Principal((GrantedPermission(INVITATIONS_CREATE),), user_id="gerente")

    with pytest.raises(PermissionDeniedError):
        queries.filter_options(principal, None)


def test_EscopoSemVinculoE403() -> None:
    queries, calls = build_queries(links={"gerente": None})
    principal = Principal((GrantedPermission(USERS_READ, "property"),), user_id="gerente")

    with pytest.raises(PermissionDeniedError):
        queries.filter_options(principal, None)

    assert "structure" not in calls.log
