"""Repositorio PostgreSQL de eventos de auditoria."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from auth_api.domain.audit import AuditEvent
from auth_api.infrastructure.database.models import AuditEventModel

_SENSITIVE_METADATA_KEYS = {
    "accesstoken",
    "access_token",
    "authorization",
    "cookie",
    "cookies",
    "database_url",
    "headers",
    "jwt_secret",
    "password",
    "passwordhash",
    "password_hash",
    "redis_key",
    "redis_url",
    "refresh_secret",
    "refreshtoken",
    "refresh_token",
    "reset_token",
    "resettoken",
    "reset_token_hash",
    "resettokenhash",
    "token",
    "tokenhash",
    "token_hash",
}


class PostgresAuditRepository:
    """Persistencia SQLAlchemy sincrona para eventos de auditoria."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def record(self, event: AuditEvent) -> None:
        safe_event = AuditEvent(
            event_id=event.event_id,
            event_type=event.event_type,
            user_id=event.user_id,
            session_id=event.session_id,
            refresh_token_id=event.refresh_token_id,
            reason=event.reason,
            success=event.success,
            metadata=_filter_sensitive_metadata(event.metadata),
            created_at=event.created_at,
        )

        with self._session_factory.begin() as session:
            session.add(AuditEventModel.create(safe_event))

    def list_events(self) -> list[AuditEvent]:
        with self._session_factory() as session:
            events = session.scalars(
                select(AuditEventModel).order_by(
                    AuditEventModel.created_at,
                    AuditEventModel.event_id,
                )
            ).all()

            return [event.to_domain() for event in events]


def _filter_sensitive_metadata(metadata: dict[str, Any]) -> dict[str, Any]:
    return deepcopy(
        {
            key: value
            for key, value in metadata.items()
            if key.lower() not in _SENSITIVE_METADATA_KEYS
        }
    )
