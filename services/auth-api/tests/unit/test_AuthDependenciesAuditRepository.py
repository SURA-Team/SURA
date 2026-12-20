from __future__ import annotations

import pytest

from auth_api.api import dependencies
from auth_api.infrastructure.repositories import (
    InMemoryAuditRepository,
    StdoutAuditRepository,
)
from auth_api.settings import AuthSettings


def test_BuildAuditRepositoryRetornaStdoutPorPadrao() -> None:
    repository = dependencies._build_audit_repository(AuthSettings())

    try:
        assert isinstance(repository, StdoutAuditRepository)
    finally:
        repository.close()


def test_BuildAuditRepositoryRetornaInMemoryQuandoBackendForMemory() -> None:
    repository = dependencies._build_audit_repository(
        AuthSettings(audit_repository_backend="memory")
    )

    assert isinstance(repository, InMemoryAuditRepository)


def test_BuildAuditRepositoryRecusaBackendPostgres() -> None:
    with pytest.raises(ValueError, match="AUDIT_REPOSITORY_BACKEND"):
        dependencies._build_audit_repository(AuthSettings(audit_repository_backend="postgres"))
