"""Repositorio SQL de auditoria, exercitado em SQLite em memoria."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.pool import StaticPool

from org_api.domain.audit import AuditAction, AuditEvent
from org_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import PostgresAuditRepository

NOW = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)


def _repository() -> PostgresAuditRepository:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return PostgresAuditRepository(create_session_factory(engine))


def _event(event_id: str, **metadata: str) -> AuditEvent:
    return AuditEvent(
        event_id=event_id,
        action=AuditAction.PROPERTY_CREATED,
        resource_type="property",
        resource_id="p-1",
        user_id="user-1",
        correlation_id="corr-1",
        metadata=dict(metadata),
        created_at=NOW,
    )


def test_RecordEListEventsPersistemOEvento() -> None:
    repository = _repository()
    event = _event("audit-1", origem="cadastro")

    repository.record(event)

    assert repository.list_events() == [event]


def test_RecordRemoveMetadadosSensiveisAntesDeGravar() -> None:
    repository = _repository()

    repository.record(
        _event("audit-1", origem="cadastro", Authorization="Bearer abc", password="segredo")
    )

    assert repository.list_events()[0].metadata == {"origem": "cadastro"}
