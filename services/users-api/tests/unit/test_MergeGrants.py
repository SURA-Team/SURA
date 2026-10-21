"""Uniao das permissoes dos perfis em `getUserAuthorization` (TASK-USER-004)."""

from __future__ import annotations

from users_api.domain.authorization import Grant, PermissionScope, merge_grants


def test_PermissaoIrrestritaApareceUmaVezSemEscopo() -> None:
    grants = [
        Grant("users.users.read", PermissionScope.PROPERTY),
        Grant("users.users.read"),
        Grant("users.users.read", PermissionScope.SECTOR),
    ]

    assert merge_grants(grants) == (Grant("users.users.read"),)


def test_SemIrrestritaApareceUmaVezPorEscopoDistinto() -> None:
    grants = [
        Grant("users.users.read", PermissionScope.SECTOR),
        Grant("users.users.read", PermissionScope.PROPERTY),
        Grant("users.users.read", PermissionScope.SECTOR),
    ]

    assert merge_grants(grants) == (
        Grant("users.users.read", PermissionScope.PROPERTY),
        Grant("users.users.read", PermissionScope.SECTOR),
    )


def test_SemPermissoesDevolveTuplaVazia() -> None:
    assert merge_grants([]) == ()
