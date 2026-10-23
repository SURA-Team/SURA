"""Perfis e substituicao das permissoes contra um PostgreSQL de verdade (TASK-USER-015).

Rodam so quando USERS_TEST_POSTGRES_URL aponta para um banco vazio e descartavel. O banco
e criado pelas migrations do Alembic, e nao pelo `create_all` dos testes de contrato.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config

from users_api.domain.authorization import Grant, PermissionScope
from users_api.infrastructure.database import (
    PermissionModel,
    RoleModel,
    UserModel,
    UserRoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_authorization_repository import (
    PostgresAuthorizationRepository,
)

POSTGRES_URL = os.environ.get("USERS_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina USERS_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def repository(
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[PostgresAuthorizationRepository]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    factory = create_session_factory(engine)
    with factory.begin() as session:
        session.add_all(
            [
                RoleModel(code="recepcao", name="Recepção", protected=False),
                UserModel(id="u-1", email="u-1@exemplo.com", status="active"),
                PermissionModel(
                    code="users.users.read",
                    service="users",
                    description="Listar, buscar e consultar usuários.",
                    allowed_scopes=[],
                    discontinued=False,
                ),
                PermissionModel(
                    code="users.invitations.create",
                    service="users",
                    description="Convidar funcionários.",
                    allowed_scopes=["property", "sector"],
                    discontinued=False,
                ),
            ]
        )
        session.flush()
        session.add(UserRoleModel(user_id="u-1", role_code="recepcao"))
    try:
        yield PostgresAuthorizationRepository(factory)
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def test_SubstituiAsPermissoesComEscopoNoPostgres(repository) -> None:
    seen: list[tuple[str, ...]] = []
    grants = [
        Grant("users.users.read"),
        Grant("users.invitations.create", PermissionScope.PROPERTY),
        Grant("users.invitations.create", PermissionScope.SECTOR),
    ]

    result = repository.replace_role_permissions("recepcao", grants, seen.append)
    # Repetir a mesma lista nao viola a chave unica (escopo nulo incluso).
    repository.replace_role_permissions("recepcao", grants, seen.append)

    assert result is not None
    role, user_ids = result
    assert user_ids == ("u-1",)
    assert seen == [("u-1",), ("u-1",)]
    assert role.permissions == (
        Grant("users.invitations.create", PermissionScope.PROPERTY),
        Grant("users.invitations.create", PermissionScope.SECTOR),
        Grant("users.users.read"),
    )
    assert repository.get_role("recepcao") == role


def test_FalhaAntesDoCommitNaoAlteraOPerfil(repository) -> None:
    def fail(user_ids: tuple[str, ...]) -> None:
        raise RuntimeError("sem confirmacao")

    with pytest.raises(RuntimeError):
        repository.replace_role_permissions(
            "recepcao", [Grant("users.users.read")], fail
        )

    assert repository.get_role("recepcao").permissions == ()


def test_ListaOsPerfisComOAdminDaMigration(repository) -> None:
    roles, total = repository.list_roles(0, 20)

    assert total == 2
    assert [(role.code, role.protected) for role in roles] == [
        ("admin", True),
        ("recepcao", False),
    ]
