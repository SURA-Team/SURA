"""Modelo SQLAlchemy de eventos de auditoria."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from auth_api.domain.audit import AuditEvent, AuditEventType
from auth_api.infrastructure.database.base import Base


class AuditEventModel(Base):
    """Tabela de auditoria estruturada do auth-api."""

    __tablename__ = "audit_events"

    event_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    user_id: Mapped[str | None] = mapped_column(
        String(64),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    session_id: Mapped[str | None] = mapped_column(
        String(64),
        ForeignKey("sessions.session_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    refresh_token_id: Mapped[str | None] = mapped_column(
        String(64),
        ForeignKey("refresh_tokens.refresh_token_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    success: Mapped[bool | None] = mapped_column(Boolean, nullable=True, index=True)
    event_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSON,
        nullable=False,
        default=dict,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
    )

    @classmethod
    def create(cls, event: AuditEvent) -> AuditEventModel:
        return cls(
            event_id=event.event_id,
            # A escrita continua restrita ao catalogo atual: um tipo removido nao pode
            # voltar a ser persistido por um evento novo.
            event_type=AuditEventType(event.event_type).value,
            user_id=event.user_id,
            session_id=event.session_id,
            refresh_token_id=event.refresh_token_id,
            reason=event.reason,
            success=event.success,
            event_metadata=dict(event.metadata),
            created_at=event.created_at,
        )

    def to_domain(self) -> AuditEvent:
        """Reconstroi o evento, preservando literalmente tipos historicos removidos."""

        try:
            event_type: AuditEventType | str = AuditEventType(self.event_type)
        except ValueError:
            # Linha gravada por uma versao anterior, com um tipo que o catalogo atual
            # nao emite mais. Nao e convertida em outro evento nem descartada.
            event_type = self.event_type

        return AuditEvent(
            event_id=self.event_id,
            event_type=event_type,
            user_id=self.user_id,
            session_id=self.session_id,
            refresh_token_id=self.refresh_token_id,
            reason=self.reason,
            success=self.success,
            metadata=dict(self.event_metadata or {}),
            created_at=_ensure_aware_utc(self.created_at),
        )


def _ensure_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)

    return value.astimezone(UTC)
