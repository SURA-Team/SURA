"""Modelos SQLAlchemy do banco `sura_notificacoes` (data-model.md da SPEC-040).

Usuario e item sao de outros servicos: ficam como texto opaco de ate 64 caracteres, sem
chave estrangeira entre bancos (ADR-001). As restricoes e os indices ficam na migracao
`notif001a` e sao repetidos aqui para que os modelos descrevam o banco por inteiro.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from notifications_api.infrastructure.database.base import Base

# `jsonb` no PostgreSQL; JSON comum no SQLite do teste das migracoes. `None` vira NULL do
# SQL, e nao o `null` do JSON: o `check` de `payload` depende disso.
JSON_TYPE = JSON(none_as_null=True).with_variant(JSONB(none_as_null=True), "postgresql")

EXTERNAL_ID_MAX_LENGTH = 64
MODULE_MAX_LENGTH = 16
EVENT_KEY_MAX_LENGTH = 128
TYPE_MAX_LENGTH = 64
GROUP_KEY_MAX_LENGTH = 160
TITLE_MAX_LENGTH = 120
SUMMARY_MAX_LENGTH = 500
ACTOR_NAME_MAX_LENGTH = 200
SCREEN_MAX_LENGTH = 32
PLATFORM_MAX_LENGTH = 16
PUSH_TOKEN_MAX_LENGTH = 4096
SHA256_HEX_LENGTH = 64


class NotificationEventModel(Base):
    """Evento publicado: guarda a idempotencia e a espera do despacho (D3 e D4)."""

    __tablename__ = "notification_events"
    __table_args__ = (
        UniqueConstraint("module", "event_key", name="uq_notification_events_module_key"),
        # Os dados do evento existem so enquanto ele espera o despacho (D15).
        CheckConstraint(
            "(processed_at IS NULL AND payload IS NOT NULL)"
            " OR (processed_at IS NOT NULL AND payload IS NULL)",
            name="ck_notification_events_payload",
        ),
        Index(
            "ix_notification_events_pending",
            "next_attempt_at",
            postgresql_where=text("processed_at IS NULL"),
        ),
        Index("ix_notification_events_occurred_at", "occurred_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    module: Mapped[str] = mapped_column(String(MODULE_MAX_LENGTH), nullable=False)
    event_key: Mapped[str] = mapped_column(String(EVENT_KEY_MAX_LENGTH), nullable=False)
    type: Mapped[str] = mapped_column(String(TYPE_MAX_LENGTH), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    payload: Mapped[dict[str, Any] | None] = mapped_column(JSON_TYPE, nullable=True)
    attempts: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    processed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class NotificationModel(Base):
    """Aviso da central: um por destinatario e evento, so dos tipos que entram nela."""

    __tablename__ = "notifications"
    __table_args__ = (
        UniqueConstraint("event_id", "recipient_id", name="uq_notifications_event_recipient"),
        # Lista por cursor (D10).
        Index(
            "ix_notifications_center",
            "recipient_id",
            text("occurred_at DESC"),
            text("id DESC"),
        ),
        # Contador, itens nao lidos e marca por item (D10 e D11).
        Index(
            "ix_notifications_unread",
            "recipient_id",
            "module",
            "item_id",
            postgresql_where=text("read_at IS NULL"),
        ),
        # Quantidade do push agrupado (D7).
        Index("ix_notifications_group", "recipient_id", "module", "group_key"),
        # Rotina de guarda (D15).
        Index("ix_notifications_occurred_at", "occurred_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    event_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("notification_events.id", name="fk_notifications_event_id"),
        nullable=False,
    )
    recipient_id: Mapped[str] = mapped_column(String(EXTERNAL_ID_MAX_LENGTH), nullable=False)
    module: Mapped[str] = mapped_column(String(MODULE_MAX_LENGTH), nullable=False)
    type: Mapped[str] = mapped_column(String(TYPE_MAX_LENGTH), nullable=False)
    item_id: Mapped[str] = mapped_column(String(EXTERNAL_ID_MAX_LENGTH), nullable=False)
    group_key: Mapped[str] = mapped_column(String(GROUP_KEY_MAX_LENGTH), nullable=False)
    title: Mapped[str] = mapped_column(String(TITLE_MAX_LENGTH), nullable=False)
    summary: Mapped[str] = mapped_column(String(SUMMARY_MAX_LENGTH), nullable=False)
    actor_id: Mapped[str | None] = mapped_column(String(EXTERNAL_ID_MAX_LENGTH), nullable=True)
    actor_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=True)
    target_screen: Mapped[str] = mapped_column(String(SCREEN_MAX_LENGTH), nullable=False)
    target_params: Mapped[dict[str, str]] = mapped_column(JSON_TYPE, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class PushDeviceModel(Base):
    """Aparelho registrado para push: um registro por aparelho e por token (D9)."""

    __tablename__ = "push_devices"
    __table_args__ = (
        UniqueConstraint("device_key", name="uq_push_devices_device_key"),
        UniqueConstraint("push_token_hash", name="uq_push_devices_token_hash"),
        CheckConstraint("platform IN ('android', 'ios')", name="ck_push_devices_platform"),
        Index("ix_push_devices_user_id", "user_id"),
        Index("ix_push_devices_expires_at", "expires_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # SHA-256 do `deviceIdentifier`; o identificador bruto nao e gravado (ADR-005).
    device_key: Mapped[str] = mapped_column(String(SHA256_HEX_LENGTH), nullable=False)
    user_id: Mapped[str] = mapped_column(String(EXTERNAL_ID_MAX_LENGTH), nullable=False)
    platform: Mapped[str] = mapped_column(String(PLATFORM_MAX_LENGTH), nullable=False)
    push_token: Mapped[str] = mapped_column(String(PUSH_TOKEN_MAX_LENGTH), nullable=False)
    push_token_hash: Mapped[str] = mapped_column(String(SHA256_HEX_LENGTH), nullable=False)
    registered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
