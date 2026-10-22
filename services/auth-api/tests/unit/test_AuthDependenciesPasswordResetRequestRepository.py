from __future__ import annotations

from auth_api.api import dependencies
from auth_api.infrastructure.repositories import (
    InMemoryPasswordResetRequestRepository,
    PostgresPasswordResetRequestRepository,
)
from auth_api.settings import AuthSettings


def test_BuildPasswordResetRequestRepositoryRetornaInMemoryPorPadrao() -> None:
    repository = dependencies._build_password_reset_request_repository(AuthSettings())

    assert isinstance(repository, InMemoryPasswordResetRequestRepository)


def test_BuildPasswordResetRequestRepositoryRetornaPostgresQuandoBackendForPostgres() -> None:
    repository = dependencies._build_password_reset_request_repository(
        AuthSettings(
            database_url="sqlite+pysqlite:///:memory:",
            password_reset_token_repository_backend="postgres",
        )
    )

    assert isinstance(repository, PostgresPasswordResetRequestRepository)


def test_BuildPasswordResetRequestRepositoryPostgresExigeDatabaseUrl() -> None:
    try:
        dependencies._build_password_reset_request_repository(
            AuthSettings(password_reset_token_repository_backend="postgres")
        )
    except ValueError as exc:
        assert "DATABASE_URL" in str(exc)
    else:
        raise AssertionError("O repositorio Postgres de recuperacao deveria exigir DATABASE_URL.")
