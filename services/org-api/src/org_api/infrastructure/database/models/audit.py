"""Modelo SQLAlchemy de eventos de auditoria de Estrutura Organizacional."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from org_api.domain.audit import AuditAction, AuditCategory, AuditEvent
from org_api.infrastructure.database.base import Base


class AuditEventModel(Base):
    """Tabela de auditoria estruturada do org-api."""

    __tablename__ = "audit_events"

    event_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    user_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    correlation_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, nullable=False)
    event_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSON,
        nullable=False,
        default=dict,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )

    @classmethod
    def create(cls, event: AuditEvent) -> AuditEventModel:
        return cls(
            event_id=event.event_id,
            category=event.category.value,
            action=event.action.value,
            resource_type=event.resource_type,
            resource_id=event.resource_id,
            user_id=event.user_id,
            correlation_id=event.correlation_id,
            success=event.success,
            event_metadata=dict(event.metadata),
            created_at=event.created_at,
        )

    def to_domain(self) -> AuditEvent:
        created_at = self.created_at
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=UTC)

        return AuditEvent(
            event_id=self.event_id,
            category=AuditCategory(self.category),
            action=AuditAction(self.action),
            resource_type=self.resource_type,
            resource_id=self.resource_id,
            user_id=self.user_id,
            correlation_id=self.correlation_id,
            success=self.success,
            metadata=dict(self.event_metadata or {}),
            created_at=created_at.astimezone(UTC),
        )
