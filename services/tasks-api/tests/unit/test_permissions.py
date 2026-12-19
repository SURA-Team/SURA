"""Catalogo `tasks` e conferencia das permissoes (SPEC-035, T013 e D3; SPEC-036, D2)."""

from __future__ import annotations

from tasks_api.domain.permissions import (
    CATALOG,
    PERMISSION_ALLOWED_SCOPES,
    PERMISSION_CATALOG,
    PERMISSION_DESCRIPTIONS,
    TASKS_CREATE,
    TASKS_READ,
    TASKS_UPDATE,
    GrantedPermission,
    Principal,
)


def test_catalogo_tem_as_tres_permissoes_sem_escopo() -> None:
    assert CATALOG == "tasks"
    assert PERMISSION_CATALOG == (
        "tasks.tasks.create",
        "tasks.tasks.read",
        "tasks.tasks.update",
    )
    assert set(PERMISSION_DESCRIPTIONS) == set(PERMISSION_CATALOG)
    assert PERMISSION_ALLOWED_SCOPES == {TASKS_CREATE: (), TASKS_READ: (), TASKS_UPDATE: ()}


def test_permissao_irrestrita_autoriza() -> None:
    principal = Principal("u-1", (GrantedPermission(TASKS_CREATE),))

    assert principal.has_unrestricted(TASKS_CREATE)
    assert not principal.has_unrestricted(TASKS_READ)


def test_permissao_com_escopo_nao_autoriza() -> None:
    principal = Principal("u-1", (GrantedPermission(TASKS_READ, scope="property"),))

    assert not principal.has_unrestricted(TASKS_READ)
