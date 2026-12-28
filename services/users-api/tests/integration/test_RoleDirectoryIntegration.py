"""`listRoleDirectory` e `includedInAdmin` contra um PostgreSQL de verdade (SPEC-002, T067).

Rodam so quando USERS_TEST_POSTGRES_URL aponta para um banco vazio e descartavel. O banco
e criado pelas migrations do Alembic, inclusive a `20261210_spec002a`, e nao pelo
`create_all` dos testes de contrato.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from users_api.domain.authorization import ActivePermission, PermissionDefinition
from users_api.domain.job_title_roles import RoleRef
from users_api.infrastructure.database import (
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
READ_ALL = "files.folders.readAll"

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina USERS_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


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
                # Fora da ordem do nome; dois com o mesmo nome, desempatados pelo codigo.
                RoleModel(code="recepcao", name="Recepção", protected=False),
                RoleModel(code="auditoria", name="Auditoria", protected=False),
                RoleModel(code="camareira-b", name="Camareira", protected=False),
                RoleModel(code="camareira-a", name="Camareira", protected=False),
                UserModel(id="u-admin", email="admin@exemplo.com", status="active"),
            ]
        )
        session.flush()
        session.add(UserRoleModel(user_id="u-admin", role_code="admin"))
    try:
        yield session_factory
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def test_DiretorioDePerfisSemOAdminOrdenadoPeloNome(factory) -> None:
    directory = PostgresAuthorizationRepository(factory).list_role_directory()

    # O `admin` da migration fica de fora (ADR-054, item 5).
    assert directory == (
        RoleRef("auditoria", "Auditoria"),
        RoleRef("camareira-a", "Camareira"),
        RoleRef("camareira-b", "Camareira"),
        RoleRef("recepcao", "Recepção"),
    )


def test_DiretorioSoComOAdminVemVazio(factory) -> None:
    with factory.begin() as session:
        session.query(RoleModel).filter(RoleModel.code != "admin").delete()

    assert PostgresAuthorizationRepository(factory).list_role_directory() == ()


def test_ColunaIncludedInAdminTemPadraoVerdadeiroNoPostgres(factory) -> None:
    # Gravada sem a coluna, como pelas versoes anteriores do servico.
    with factory.begin() as session:
        session.execute(
            text(
                "INSERT INTO permissions (code, service, description, allowed_scopes,"
                " discontinued) VALUES ('files.files.read', 'files', 'Ler.', '[]', false)"
            )
        )

    assert PostgresAuthorizationRepository(factory).list_active_permissions() == (
        ActivePermission("files.files.read", included_in_admin=True),
    )


def test_MudancaDeIncludedInAdminTrazOsUsuariosComAdmin(factory) -> None:
    repository = PostgresAuthorizationRepository(factory)
    catalog = [PermissionDefinition(READ_ALL, "Ler todas as pastas.", ())]
    repository.replace_catalog("files", catalog, lambda change: None)

    change = repository.replace_catalog(
        "files",
        [PermissionDefinition(READ_ALL, "Ler todas as pastas.", (), included_in_admin=False)],
        lambda change: None,
    )

    assert change.admin_access_changed == (READ_ALL,)
    assert change.admin_user_ids == ("u-admin",)
    assert repository.list_active_permissions() == (
        ActivePermission(READ_ALL, included_in_admin=False),
    )
