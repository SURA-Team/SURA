"""Modelos SQLAlchemy do banco `sura_tarefas` (data-model.md da SPEC-035 e da SPEC-036).

Usuario, propriedade, setor, conversa e mensagem sao de outros servicos: ficam como texto
opaco de ate 64 caracteres, sem chave estrangeira entre bancos. As restricoes e os indices
ficam nas migracoes `tar001a`, `tar002a`, `tar003a` e `tar004a` e sao repetidos aqui para
que os modelos descrevam o banco por inteiro.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, time
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    Time,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from tasks_api.infrastructure.database.base import Base

# `jsonb` no PostgreSQL; JSON comum no SQLite do teste das migracoes.
CHANGES_TYPE = JSON().with_variant(JSONB(), "postgresql")

TITLE_MAX_LENGTH = 200
DESCRIPTION_MAX_LENGTH = 4000
EXTERNAL_ID_MAX_LENGTH = 64
IDEMPOTENCY_KEY_MAX_LENGTH = 255
RETURN_REASON_MAX_LENGTH = 500


class TaskModel(Base):
    """Tarefa: um titulo, um responsavel e, opcionalmente, prazo e origem."""

    __tablename__ = "tasks"
    __table_args__ = (
        UniqueConstraint("created_by", "idempotency_key", name="uq_tasks_created_by_idempotency"),
        CheckConstraint("status IN ('todo', 'inProgress', 'done')", name="ck_tasks_status"),
        # Origem: as duas colunas so com `source_type`, e as duas juntas (D9).
        CheckConstraint(
            "(source_type IS NULL AND source_conversation_id IS NULL"
            " AND source_message_id IS NULL)"
            " OR (source_type IS NOT NULL AND source_type = 'chatMessage'"
            " AND source_conversation_id IS NOT NULL"
            " AND source_message_id IS NOT NULL)",
            name="ck_tasks_source",
        ),
        CheckConstraint(
            "due_time IS NULL OR due_date IS NOT NULL", name="ck_tasks_due_time_with_date"
        ),
        # Devolucao (SPEC-036, D5): os tres dados juntos, e so a devolvida sem responsavel.
        CheckConstraint(
            "(returned_by IS NULL) = (returned_at IS NULL)"
            " AND (returned_at IS NULL) = (return_reason IS NULL)",
            name="ck_tasks_return_complete",
        ),
        CheckConstraint(
            "(assignee_id IS NULL) = (returned_at IS NOT NULL)",
            name="ck_tasks_assignee_or_returned",
        ),
        CheckConstraint(
            "deletion_reason IN ('assignee_inactivated', 'deleted_by_creator')",
            name="ck_tasks_deletion_reason",
        ),
        CheckConstraint("version >= 1", name="ck_tasks_version"),
        # Etapa do aviso de prazo (SPEC-037, D7): 0 nenhuma, 1 vespera, 2 dia, 3 atraso.
        CheckConstraint(
            "deadline_notice_stage BETWEEN 0 AND 3", name="ck_tasks_deadline_notice_stage"
        ),
        # Reconciliacao e listas da SPEC-036: so as tarefas em aberto.
        Index(
            "ix_tasks_open_assignee",
            "assignee_id",
            postgresql_where=text("status <> 'done' AND deleted_at IS NULL"),
        ),
        Index("ix_tasks_created_by", "created_by"),
        # Concluidas recentes de Minhas tarefas (SPEC-036, D3).
        Index(
            "ix_tasks_done_assignee",
            "assignee_id",
            text("completed_at DESC"),
            postgresql_where=text("status = 'done' AND deleted_at IS NULL"),
        ),
        Index(
            "ix_tasks_done_created_by",
            "created_by",
            text("completed_at DESC"),
            postgresql_where=text("status = 'done' AND deleted_at IS NULL"),
        ),
        # Candidatas da rotina de avisos de prazo (SPEC-037, D4).
        Index(
            "ix_tasks_deadline_notice",
            "due_date",
            postgresql_where=text(
                "status <> 'done' AND deleted_at IS NULL AND assignee_id IS NOT NULL"
                " AND due_date IS NOT NULL AND deadline_notice_stage < 3"
            ),
        ),
        # Expurgo (SPEC-035, D14): a guarda da excluida conta da exclusao (SPEC-036, D24).
        Index("ix_tasks_retention", func.coalesce(text("deleted_at"), text("completed_at"))),
        # Busca (SPEC-039, D1 e D4): o texto, so no PostgreSQL, e o responsavel.
        Index(
            "ix_tasks_search_text",
            text("to_tsvector('simple', search_text)"),
            postgresql_using="gin",
            postgresql_where=text("deleted_at IS NULL AND search_text IS NOT NULL"),
        ).ddl_if(dialect="postgresql"),
        Index(
            "ix_tasks_assignee_visible",
            "assignee_id",
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(TITLE_MAX_LENGTH), nullable=False)
    description: Mapped[str | None] = mapped_column(
        String(DESCRIPTION_MAX_LENGTH), nullable=True
    )
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    created_by: Mapped[str] = mapped_column(String(EXTERNAL_ID_MAX_LENGTH), nullable=False)
    # Nulo so na tarefa devolvida.
    assignee_id: Mapped[str | None] = mapped_column(
        String(EXTERNAL_ID_MAX_LENGTH), nullable=True
    )
    assignee_property_id: Mapped[str | None] = mapped_column(
        String(EXTERNAL_ID_MAX_LENGTH), nullable=True
    )
    assignee_sector_id: Mapped[str | None] = mapped_column(
        String(EXTERNAL_ID_MAX_LENGTH), nullable=True
    )
    created_by_property_id: Mapped[str | None] = mapped_column(
        String(EXTERNAL_ID_MAX_LENGTH), nullable=True
    )
    created_by_sector_id: Mapped[str | None] = mapped_column(
        String(EXTERNAL_ID_MAX_LENGTH), nullable=True
    )
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    due_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    source_type: Mapped[str | None] = mapped_column(String(16), nullable=True)
    source_conversation_id: Mapped[str | None] = mapped_column(
        String(EXTERNAL_ID_MAX_LENGTH), nullable=True
    )
    source_message_id: Mapped[str | None] = mapped_column(
        String(EXTERNAL_ID_MAX_LENGTH), nullable=True
    )
    idempotency_key: Mapped[str] = mapped_column(
        String(IDEMPOTENCY_KEY_MAX_LENGTH), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deletion_reason: Mapped[str | None] = mapped_column(String(32), nullable=True)
    # Controle otimista (SPEC-036, D4): soma 1 a cada alteracao, da pessoa ou do sistema.
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))
    returned_by: Mapped[str | None] = mapped_column(
        String(EXTERNAL_ID_MAX_LENGTH), nullable=True
    )
    returned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    return_reason: Mapped[str | None] = mapped_column(
        String(RETURN_REASON_MAX_LENGTH), nullable=True
    )
    # Avisos de prazo (SPEC-037, D5 e D7). Nao somam a `version`: nao mudam o que a
    # pessoa ve.
    notice_anchor_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    deadline_notice_stage: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, server_default=text("0")
    )
    # Titulo e descricao normalizados para a busca (SPEC-039, D2): gravado junto com eles,
    # sem somar `version`; nulo ate a gravacao ou o preenchimento das tarefas antigas.
    search_text: Mapped[str | None] = mapped_column(Text, nullable=True)


class TaskHistoryModel(Base):
    """Item do historico da tarefa (ADR-029): so inclusao e leitura para o servico."""

    __tablename__ = "task_history"
    __table_args__ = (
        CheckConstraint(
            "actor_type <> 'user' OR actor_id IS NOT NULL", name="ck_task_history_user_actor"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # Sem cascata: o expurgo apaga o historico explicitamente, junto com a tarefa (D14).
    task_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("tasks.id", name="fk_task_history_task_id"), nullable=False
    )
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    actor_type: Mapped[str] = mapped_column(String(8), nullable=False)
    actor_id: Mapped[str | None] = mapped_column(String(EXTERNAL_ID_MAX_LENGTH), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    changes: Mapped[list[dict[str, Any]]] = mapped_column(CHANGES_TYPE, nullable=False)
    reason: Mapped[str | None] = mapped_column(String(32), nullable=True)
    correlation_id: Mapped[str | None] = mapped_column(String(128), nullable=True)


class NotificationOutboxModel(Base):
    """Pedido de envio de aviso ao Servico de Notificacoes (SPEC-037, D3).

    Gravado na transacao do fato e apagado quando o 202 chega. Sem titulo nem descricao da
    tarefa: o evento leva so identificadores (D2). O de mais de 30 dias e apagado pela
    rotina `publish_notifications`.
    """

    __tablename__ = "notification_outbox"
    __table_args__ = (Index("ix_notification_outbox_next_attempt", "next_attempt_at"),)

    # A mesma em toda repeticao: o Servico de Notificacoes devolve `duplicate` (D8).
    event_key: Mapped[str] = mapped_column(String(128), primary_key=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    # O `NotificationEvent` pronto, em camelCase, conforme o contrato de Notificacoes.
    event: Mapped[dict[str, Any]] = mapped_column(CHANGES_TYPE, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    # Quando tentar de novo; tambem a reserva de 60 segundos de quem esta publicando.
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    # So o codigo do erro, sem conteudo.
    last_error: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
