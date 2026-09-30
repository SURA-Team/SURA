from __future__ import annotations

from auth_api.api import dependencies
from auth_api.infrastructure.repositories import (
    InMemorySessionRepository,
    PostgresSessionRepository,
)
from auth_api.settings import AuthSettings


def test_BuildSessionRepositoryRetornaInMemoryPorPadrao() -> None:
    repository = dependencies._build_session_repository(AuthSettings())

    assert isinstance(repository, InMemorySessionRepository)


def test_BuildSessionRepositoryRetornaPostgresQuandoBackendForPostgres() -> None:
    repository = dependencies._build_session_repository(
        AuthSettings(
            database_url="sqlite+pysqlite:///:memory:",
            session_repository_backend="postgres",
        )
    )

    assert isinstance(repository, PostgresSessionRepository)


def test_BuildSessionRepositoryPostgresExigeDatabaseUrl() -> None:
    try:
        dependencies._build_session_repository(
            AuthSettings(session_repository_backend="postgres")
        )
    except ValueError as exc:
        assert "DATABASE_URL" in str(exc)
    else:
        raise AssertionError("Postgres session repository deveria exigir DATABASE_URL.")
