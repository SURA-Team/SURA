"""Concessao das permissoes de Tarefas contra um PostgreSQL de verdade (SPEC-035, T027;
SPEC-036, T018).

Rodam so quando USERS_TEST_POSTGRES_URL aponta para um banco vazio e descartavel. O banco
e criado pelas migrations do Alembic.
"""

from __future__ import annotations

import os
from collections.abc import Iterator, Sequence
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.role_service import RoleService
from users_api.grant_permissions_to_all_roles import (
    PERMISSIONS_TO_GRANT,
    grant_to_all_roles,
)
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    PermissionModel,
    RoleModel,
    RolePermissionModel,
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


class _Invalidator:
    def invalidate_all(self, correlation_id: str | None) -> None:
        raise AssertionError("nao usado")

    def invalidate_users(self, user_ids: Sequence[str], correlation_id: str | None) -> None:
        return None


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def factory(monkeypatch: pytest.MonkeyPatch) -> Iterator[sessionmaker[Session]]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    session_factory = create_session_factory(engine)
    with session_factory.begin() as session:
        session.add_all(
            [
                RoleModel(code="recepcao", name="Recepção", protected=False),
                RoleModel(code="governanca", name="Governança", protected=False),
                *[
                    PermissionModel(
                        code=code,
                        service="tasks",
                        description=code,
                        allowed_scopes=[],
                        discontinued=False,
                    )
                    for code in PERMISSIONS_TO_GRANT
                ],
            ]
        )
    try:
        yield session_factory
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def _grants(factory: sessionmaker[Session]) -> set[tuple[str, str]]:
    with factory() as session:
        rows = session.execute(
            select(RolePermissionModel.role_code, RolePermissionModel.permission_code).where(
                RolePermissionModel.permission_code.in_(PERMISSIONS_TO_GRANT)
            )
        ).all()
    return {(role, code) for role, code in rows}


def test_dois_perfis_recebem_as_tres_e_a_segunda_execucao_nao_muda_nada(
    factory: sessionmaker[Session],
) -> None:
    repository = PostgresAuthorizationRepository(factory)
    audit = InMemoryAuditTrail()
    service = RoleService(repository, _Invalidator(), audit)

    first = grant_to_all_roles(repository, service, "corr-1")
    second = grant_to_all_roles(repository, service, "corr-2")

    expected = {(role, code) for role in ("recepcao", "governanca") for code in PERMISSIONS_TO_GRANT}
    assert _grants(factory) == expected
    assert set(first.changed) == {"recepcao", "governanca"}
    assert second.changed == ()
    assert len(audit.events) == 2


def test_quem_ja_tem_as_duas_primeiras_recebe_so_a_terceira(
    factory: sessionmaker[Session],
) -> None:
    repository = PostgresAuthorizationRepository(factory)
    audit = InMemoryAuditTrail()
    service = RoleService(repository, _Invalidator(), audit)
    grant_to_all_roles(
        repository, service, "corr-1", permissions=("tasks.tasks.create", "tasks.tasks.read")
    )
    before = _grants(factory)
    audit.events.clear()

    first = grant_to_all_roles(repository, service, "corr-2")
    second = grant_to_all_roles(repository, service, "corr-3")

    assert _grants(factory) - before == {
        ("recepcao", "tasks.tasks.update"),
        ("governanca", "tasks.tasks.update"),
    }
    assert set(first.changed) == {"recepcao", "governanca"}
    assert second.changed == ()
    # Um evento por perfil alterado.
    assert len(audit.events) == 2
