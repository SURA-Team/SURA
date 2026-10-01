from __future__ import annotations

from auth_api.api import dependencies
from auth_api.infrastructure.repositories import (
    InMemoryAuditRepository,
    PostgresAuditRepository,
)
from auth_api.settings import AuthSettings


def test_BuildAuditRepositoryRetornaInMemoryPorPadrao() -> None:
    repository = dependencies._build_audit_repository(AuthSettings())

    assert isinstance(repository, InMemoryAuditRepository)


def test_BuildAuditRepositoryRetornaPostgresQuandoBackendForPostgres() -> None:
    repository = dependencies._build_audit_repository(
        AuthSettings(
            database_url="sqlite+pysqlite:///:memory:",
            audit_repository_backend="postgres",
        )
    )

    assert isinstance(repository, PostgresAuditRepository)


def test_BuildAuditRepositoryPostgresExigeDatabaseUrl() -> None:
    try:
        dependencies._build_audit_repository(AuthSettings(audit_repository_backend="postgres"))
    except ValueError as exc:
        assert "DATABASE_URL" in str(exc)
    else:
        raise AssertionError("Postgres audit repository deveria exigir DATABASE_URL.")
