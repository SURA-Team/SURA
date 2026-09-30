from __future__ import annotations

from auth_api.api import dependencies
from auth_api.application.password_service import PasswordService
from auth_api.domain.user import UserStatus
from auth_api.infrastructure.repositories import (
    InMemoryUserRepository,
    PostgresUserRepository,
)
from auth_api.settings import AuthSettings


def test_BuildUserRepositoryRetornaRepositorioVazioQuandoUsuarioDevEstaDesabilitado() -> None:
    repository = dependencies._build_user_repository(
        AuthSettings(auth_dev_user_enabled=False),
        PasswordService(),
    )

    assert isinstance(repository, InMemoryUserRepository)
    assert repository.get_by_email("admin@sura.local") is None


def test_BuildUserRepositoryRetornaPostgresQuandoBackendForPostgres() -> None:
    repository = dependencies._build_user_repository(
        AuthSettings(
            database_url="sqlite+pysqlite:///:memory:",
            user_repository_backend="postgres",
        ),
        PasswordService(),
    )

    assert isinstance(repository, PostgresUserRepository)


def test_BuildUserRepositoryPostgresExigeDatabaseUrl() -> None:
    try:
        dependencies._build_user_repository(
            AuthSettings(user_repository_backend="postgres"),
            PasswordService(),
        )
    except ValueError as exc:
        assert "DATABASE_URL" in str(exc)
    else:
        raise AssertionError("Postgres user repository deveria exigir DATABASE_URL.")


def test_BuildUserRepositorySeedDevUserComSenhaHashRolesEStatus() -> None:
    password_service = PasswordService()
    repository = dependencies._build_user_repository(
        AuthSettings(
            auth_dev_user_enabled=True,
            auth_dev_user_id="dev-admin",
            auth_dev_user_email="Admin@Sura.Local",
            auth_dev_user_password="Admin@123456",
            auth_dev_user_roles=("admin", "operador"),
            auth_dev_user_status="ACTIVE",
        ),
        password_service,
    )

    user = repository.get_by_email("admin@sura.local")

    assert user is not None
    assert user.user_id == "dev-admin"
    assert user.email == "admin@sura.local"
    assert user.password_hash != "Admin@123456"
    assert password_service.verify_password("Admin@123456", user.password_hash) is True
    assert user.roles == ("admin", "operador")
    assert user.status == UserStatus.ACTIVE


def test_BuildUserRepositoryMapeiaStatusNaoAtivoDoUsuarioDev() -> None:
    repository = dependencies._build_user_repository(
        AuthSettings(
            auth_dev_user_enabled=True,
            auth_dev_user_email="blocked@sura.local",
            auth_dev_user_password="Admin@123456",
            auth_dev_user_status="BLOCKED",
        ),
        PasswordService(),
    )

    user = repository.get_by_email("blocked@sura.local")

    assert user is not None
    assert user.status == UserStatus.BLOCKED
