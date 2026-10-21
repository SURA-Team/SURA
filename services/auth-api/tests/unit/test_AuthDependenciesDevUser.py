from __future__ import annotations

import pytest

from auth_api.api import dependencies
from auth_api.application.directory_user_repository import DirectoryUserRepository
from auth_api.application.password_service import PasswordService
from auth_api.infrastructure.clients import UsersApiUserDirectory
from auth_api.infrastructure.repositories import (
    InMemoryCredentialRepository,
    PostgresCredentialRepository,
)
from auth_api.settings import AuthSettings


@pytest.mark.parametrize("backend", ["memory", "postgres"])
def test_UserRepositoryBackendNaoSelecionaAOrigemDeEmailESituacao(backend: str) -> None:
    repository = dependencies._build_user_repository(
        AuthSettings(database_url="sqlite+pysqlite:///:memory:", user_repository_backend=backend),
        PasswordService(),
    )

    # Nos dois backends, e-mail e situacao vem do Servico de Usuarios (TASK-AUTH-030).
    assert isinstance(repository, DirectoryUserRepository)
    assert isinstance(repository._directory, UsersApiUserDirectory)


def test_BuildCredentialRepositoryRetornaRepositorioVazioQuandoUsuarioDevEstaDesabilitado() -> None:
    repository = dependencies._build_credential_repository(
        AuthSettings(auth_dev_user_enabled=False),
        PasswordService(),
    )

    assert isinstance(repository, InMemoryCredentialRepository)
    assert repository.get_by_id("user-1") is None


def test_BuildCredentialRepositoryRetornaPostgresQuandoBackendForPostgres() -> None:
    repository = dependencies._build_credential_repository(
        AuthSettings(
            database_url="sqlite+pysqlite:///:memory:",
            user_repository_backend="postgres",
        ),
        PasswordService(),
    )

    assert isinstance(repository, PostgresCredentialRepository)


def test_BuildCredentialRepositoryPostgresExigeDatabaseUrl() -> None:
    with pytest.raises(ValueError, match="DATABASE_URL"):
        dependencies._build_credential_repository(
            AuthSettings(user_repository_backend="postgres"),
            PasswordService(),
        )


def test_BuildCredentialRepositorySeedDevUserComSenhaHashERoles() -> None:
    password_service = PasswordService()
    repository = dependencies._build_credential_repository(
        AuthSettings(
            auth_dev_user_enabled=True,
            auth_dev_user_id="dev-admin",
            auth_dev_user_password="Admin@123456",
            auth_dev_user_roles=("admin", "operador"),
        ),
        password_service,
    )

    credential = repository.get_by_id("dev-admin")

    assert credential is not None
    assert credential.password_hash != "Admin@123456"
    assert password_service.verify_password("Admin@123456", credential.password_hash) is True
    assert credential.roles == ("admin", "operador")
