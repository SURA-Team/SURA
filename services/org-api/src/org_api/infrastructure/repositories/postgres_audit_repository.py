"""Repositorio PostgreSQL de eventos de auditoria."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from org_api.domain.audit import AuditEvent
from org_api.infrastructure.database.models.audit import AuditEventModel

# Senha, token e segredo nunca sao gravados na auditoria (ADR-008).
_SENSITIVE_METADATA_KEYS = {
    "accesstoken",
    "access_token",
    "authorization",
    "cookie",
    "database_url",
    "password",
    "refreshtoken",
    "refresh_token",
    "secret",
    "token",
}


class PostgresAuditRepository:
    """Persistencia SQLAlchemy sincrona dos eventos de auditoria."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def record(self, event: AuditEvent) -> None:
        with self._session_factory.begin() as session:
            session.add(safe_audit_event_model(event))

    def list_events(self) -> list[AuditEvent]:
        with self._session_factory() as session:
            models = session.scalars(
                select(AuditEventModel).order_by(
                    AuditEventModel.created_at,
                    AuditEventModel.event_id,
                )
            ).all()

            return [model.to_domain() for model in models]


def safe_audit_event_model(event: AuditEvent) -> AuditEventModel:
    """Monta o modelo do evento sem os metadados sensiveis."""

    return AuditEventModel.create(
        replace(event, metadata=_filter_sensitive_metadata(event.metadata))
    )


def _filter_sensitive_metadata(metadata: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in metadata.items()
        if key.lower() not in _SENSITIVE_METADATA_KEYS
    }
