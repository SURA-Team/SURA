"""Modelos SQLAlchemy do banco `sura_chat` (modelo de dados da SPEC-022).

O Chat nao guarda nome, foto, cargo, propriedade, e-mail nem telefone de colaborador: so
os identificadores. A unica copia de outro servico e a situacao e a lotacao do colaborador
em `chat_members`. As restricoes (CHECK e indices unicos parciais) ficam na migracao
0001 e sao repetidas aqui para que os modelos descrevam o banco por inteiro.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from chat_api.infrastructure.database.base import Base

# Identificador fixo do canal geral, criado pela migracao 0001 (pesquisa da SPEC-022, R5).
GENERAL_CHANNEL_ID = uuid.UUID("00000000-0000-4000-8000-000000000001")


class ChatMemberModel(Base):
    """Situacao e lotacao do colaborador, copiadas do Servico de Usuarios."""

    __tablename__ = "chat_members"
    __table_args__ = (
        CheckConstraint("status IN ('active', 'inactive')", name="ck_chat_members_status"),
        # O inativo nao tem lotacao vigente no Chat (contrato, `MemberSyncInput`).
        CheckConstraint(
            "status = 'active' OR property_id IS NULL",
            name="ck_chat_members_inactive_without_property",
        ),
    )

    user_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    property_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    effective_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ConversationModel(Base):
    """Conversa 1 pra 1, grupo ou canal (geral, da propriedade ou manual)."""

    __tablename__ = "conversations"
    __table_args__ = (
        CheckConstraint(
            "type IN ('direct', 'group', 'channel')", name="ck_conversations_type"
        ),
        CheckConstraint(
            "(type = 'direct' AND channel_kind IS NULL AND property_id IS NULL"
            " AND name IS NULL AND direct_key IS NOT NULL)"
            " OR (type = 'group' AND channel_kind IS NULL AND property_id IS NULL"
            " AND name IS NOT NULL AND direct_key IS NULL)"
            " OR (type = 'channel' AND channel_kind = 'general' AND property_id IS NULL"
            " AND name IS NULL AND direct_key IS NULL)"
            " OR (type = 'channel' AND channel_kind = 'property' AND property_id IS NOT NULL"
            " AND name IS NULL AND direct_key IS NULL)"
            " OR (type = 'channel' AND channel_kind = 'manual' AND property_id IS NULL"
            " AND name IS NOT NULL AND direct_key IS NULL)",
            name="ck_conversations_shape",
        ),
        CheckConstraint(
            "name IS NULL OR (char_length(name) BETWEEN 1 AND 80 AND name = btrim(name))",
            name="ck_conversations_name",
        ),
        # Aviso de propriedade inativada so no canal de propriedade (SPEC-026, chat_s026).
        CheckConstraint(
            "property_inactivated_at IS NULL"
            " OR (channel_kind IS NOT NULL AND channel_kind = 'property')",
            name="ck_conversations_property_inactivated",
        ),
        Index(
            "uq_conversations_general_channel",
            "channel_kind",
            unique=True,
            postgresql_where=text("channel_kind = 'general'"),
        ),
        Index(
            "uq_conversations_property_channel",
            "property_id",
            unique=True,
            postgresql_where=text("channel_kind = 'property'"),
        ),
        Index(
            "uq_conversations_direct_key",
            "direct_key",
            unique=True,
            postgresql_where=text("type = 'direct'"),
        ),
        Index(
            "ix_conversations_last_activity",
            text("last_activity_at DESC"),
            text("id DESC"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    type: Mapped[str] = mapped_column(String(16), nullable=False)
    channel_kind: Mapped[str | None] = mapped_column(String(16), nullable=True)
    property_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    name: Mapped[str | None] = mapped_column(Text, nullable=True)
    direct_key: Mapped[str | None] = mapped_column(String(129), nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_activity_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_message_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # Ultimo `seq` usado (SPEC-024, migracao chat002).
    last_seq: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=0, server_default=text("0")
    )
    # Primeira vez que a reconciliacao viu a propriedade inativa (SPEC-026, pesquisa R4).
    property_inactivated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class ConversationParticipantModel(Base):
    """Periodo de participacao de um colaborador numa conversa."""

    __tablename__ = "conversation_participants"
    __table_args__ = (
        CheckConstraint("role IN ('owner', 'member')", name="ck_participants_role"),
        CheckConstraint(
            "left_reason IS NULL OR left_reason IN ('left', 'removed', 'transferred', "
            "'inactivated')",
            name="ck_participants_left_reason",
        ),
        # Periodo encerrado tem motivo; vigente, nao.
        CheckConstraint(
            "(left_at IS NULL AND left_reason IS NULL AND removed_by IS NULL)"
            " OR (left_at IS NOT NULL AND left_reason IS NOT NULL)",
            name="ck_participants_period",
        ),
        CheckConstraint(
            "removed_by IS NULL OR left_reason = 'removed'",
            name="ck_participants_removed_by",
        ),
        CheckConstraint(
            "left_at IS NULL OR left_at >= joined_at", name="ck_participants_period_order"
        ),
        # Limites do periodo por `seq` (SPEC-026, pesquisa R1; migracao chat_s026).
        CheckConstraint(
            "(left_at IS NULL) = (left_seq IS NULL)", name="ck_participants_left_seq"
        ),
        CheckConstraint(
            "left_seq IS NULL OR left_seq >= joined_seq", name="ck_participants_seq_order"
        ),
        Index(
            "uq_participants_current_period",
            "conversation_id",
            "user_id",
            unique=True,
            postgresql_where=text("left_at IS NULL"),
        ),
        Index(
            "uq_participants_current_owner",
            "conversation_id",
            unique=True,
            postgresql_where=text("role = 'owner' AND left_at IS NULL"),
        ),
        Index("ix_participants_user_left_at", "user_id", "left_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("conversations.id"), nullable=False
    )
    user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    can_publish: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    left_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    left_reason: Mapped[str | None] = mapped_column(String(16), nullable=True)
    removed_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # Ultimo `seq` visto no periodo (SPEC-024, pesquisa R9): so avanca.
    last_read_seq: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=0, server_default=text("0")
    )
    # `last_seq` da conversa na entrada e na saida, gravados dentro da trava da conversa
    # (SPEC-026, pesquisa R1). `left_seq` e nulo no periodo vigente.
    joined_seq: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=0, server_default=text("0")
    )
    left_seq: Mapped[int | None] = mapped_column(BigInteger, nullable=True)


class MessageModel(Base):
    """Mensagem de texto de uma conversa (modelo de dados da SPEC-024, `messages`)."""

    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint("char_length(body) BETWEEN 1 AND 4000", name="ck_messages_body_length"),
        CheckConstraint("seq >= 1", name="ck_messages_seq_positive"),
        Index("uq_messages_conversation_seq", "conversation_id", "seq", unique=True),
        Index("uq_messages_author_client_id", "author_user_id", "client_message_id", unique=True),
        # Lotes do expurgo (SPEC-026, pesquisa R7).
        Index("ix_messages_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("conversations.id"), nullable=False
    )
    seq: Mapped[int] = mapped_column(BigInteger, nullable=False)
    author_user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    client_message_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class RealtimeTicketModel(Base):
    """Ticket de uso unico da conexao em tempo real (ADR-043): so o hash e gravado."""

    __tablename__ = "realtime_tickets"
    __table_args__ = (Index("ix_realtime_tickets_expires_at", "expires_at"),)

    ticket_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    session_id: Mapped[str] = mapped_column(String(128), nullable=False)
    connection_expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ConversationHistoryModel(Base):
    """Item do historico funcional da conversa (ADR-029): so inclusao e leitura."""

    __tablename__ = "conversation_history"
    __table_args__ = (
        CheckConstraint(
            "action IN ('conversationCreated', 'participantAdded', 'participantRemoved', "
            "'participantLeft', 'participantJoined', 'participantDeparted', 'ownerChanged', "
            "'publisherGranted', 'publisherRevoked', 'propertyInactivated')",
            name="ck_history_action",
        ),
        # Propriedade de destino so na saida por transferencia (SPEC-026, pesquisa R5).
        CheckConstraint(
            "target_property_id IS NULL"
            " OR (action = 'participantDeparted' AND reason IS NOT NULL AND reason = 'transfer')",
            name="ck_history_target_property",
        ),
        CheckConstraint(
            "reason IS NULL OR reason IN ('activation', 'transfer', 'inactivation', "
            "'reactivation', 'ownerLeft', 'ownerInactivated')",
            name="ck_history_reason",
        ),
        Index(
            "ix_history_conversation_occurred",
            "conversation_id",
            text("occurred_at DESC"),
            text("id DESC"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("conversations.id"), nullable=False
    )
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    actor_user_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    subject_user_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reason: Mapped[str | None] = mapped_column(String(32), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    correlation_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    # Propriedade de destino da transferencia (SPEC-026, pesquisa R5).
    target_property_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
