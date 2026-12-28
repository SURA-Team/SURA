from __future__ import annotations

from auth_api.api import dependencies
from auth_api.infrastructure.repositories import (
    InMemoryRefreshTokenRepository,
    PostgresRefreshTokenRepository,
)
from auth_api.settings import AuthSettings


def test_BuildRefreshTokenRepositoryRetornaInMemoryPorPadrao() -> None:
    repository = dependencies._build_refresh_token_repository(AuthSettings())

    assert isinstance(repository, InMemoryRefreshTokenRepository)


def test_BuildRefreshTokenRepositoryRetornaPostgresQuandoBackendForPostgres() -> None:
    repository = dependencies._build_refresh_token_repository(
        AuthSettings(
            database_url="sqlite+pysqlite:///:memory:",
            refresh_token_repository_backend="postgres",
        )
    )

    assert isinstance(repository, PostgresRefreshTokenRepository)


def test_BuildRefreshTokenRepositoryPostgresExigeDatabaseUrl() -> None:
    try:
        dependencies._build_refresh_token_repository(
            AuthSettings(refresh_token_repository_backend="postgres")
        )
    except ValueError as exc:
        assert "DATABASE_URL" in str(exc)
    else:
        raise AssertionError("Postgres refresh token repository deveria exigir DATABASE_URL.")
