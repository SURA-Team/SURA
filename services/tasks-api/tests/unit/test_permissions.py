"""Catalogo `tasks` e conferencia das permissoes (SPEC-035, T013; D3)."""

from __future__ import annotations

from tasks_api.domain.permissions import (
    CATALOG,
    PERMISSION_ALLOWED_SCOPES,
    PERMISSION_CATALOG,
    PERMISSION_DESCRIPTIONS,
    TASKS_CREATE,
    TASKS_READ,
    GrantedPermission,
    Principal,
)


def test_catalogo_tem_as_duas_permissoes_sem_escopo() -> None:
    assert CATALOG == "tasks"
    assert PERMISSION_CATALOG == ("tasks.tasks.create", "tasks.tasks.read")
    assert set(PERMISSION_DESCRIPTIONS) == set(PERMISSION_CATALOG)
    assert PERMISSION_ALLOWED_SCOPES == {TASKS_CREATE: (), TASKS_READ: ()}


def test_permissao_irrestrita_autoriza() -> None:
    principal = Principal("u-1", (GrantedPermission(TASKS_CREATE),))

    assert principal.has_unrestricted(TASKS_CREATE)
    assert not principal.has_unrestricted(TASKS_READ)


def test_permissao_com_escopo_nao_autoriza() -> None:
    principal = Principal("u-1", (GrantedPermission(TASKS_READ, scope="property"),))

    assert not principal.has_unrestricted(TASKS_READ)
