from __future__ import annotations

from auth_api.api import dependencies
from auth_api.infrastructure.repositories import (
    InMemoryPasswordResetTokenRepository,
    PostgresPasswordResetTokenRepository,
)
from auth_api.settings import AuthSettings


def test_BuildPasswordResetTokenRepositoryRetornaInMemoryPorPadrao() -> None:
    repository = dependencies._build_password_reset_token_repository(AuthSettings())

    assert isinstance(repository, InMemoryPasswordResetTokenRepository)


def test_BuildPasswordResetTokenRepositoryRetornaPostgresQuandoBackendForPostgres() -> None:
    repository = dependencies._build_password_reset_token_repository(
        AuthSettings(
            database_url="sqlite+pysqlite:///:memory:",
            password_reset_token_repository_backend="postgres",
        )
    )

    assert isinstance(repository, PostgresPasswordResetTokenRepository)


def test_BuildPasswordResetTokenRepositoryPostgresExigeDatabaseUrl() -> None:
    try:
        dependencies._build_password_reset_token_repository(
            AuthSettings(password_reset_token_repository_backend="postgres")
        )
    except ValueError as exc:
        assert "DATABASE_URL" in str(exc)
    else:
        raise AssertionError("Postgres password reset token repository deveria exigir DATABASE_URL.")
