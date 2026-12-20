"""Modelo SQLAlchemy do pedido de envio de avisos (SPEC-040, D3)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from files_api.infrastructure.database.base import Base


class NotificationOutboxModel(Base):
    """Pedido de envio de aviso ao Servico de Notificacoes.

    Gravado na transacao que muda a situacao do arquivo e apagado quando o 202 chega.
    Guarda o nome do arquivo so enquanto o pedido nao e aceito; o que tem mais de 30 dias
    e apagado pela rotina.
    """

    __tablename__ = "notification_outbox"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    # A mesma em toda repeticao: o Servico de Notificacoes devolve `duplicate`.
    event_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    # O `NotificationEvent` pronto, conforme o contrato de Notificacoes.
    event: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False
    )
    attempts: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    next_attempt_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    # So o codigo do erro, sem conteudo.
    last_error: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
