"""Modelos SQLAlchemy do banco `sura_chat` (modelo de dados da SPEC-022).

O Chat nao guarda nome, foto, cargo, propriedade, e-mail nem telefone de colaborador: so
os identificadores. A unica copia de outro servico e a situacao e a lotacao do colaborador
em `chat_members`. As restricoes (CHECK e indices unicos parciais) ficam na migracao
0001 e sao repetidas aqui para que os modelos descrevam o banco por inteiro.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from chat_api.infrastructure.database.base import Base

# Identificador fixo do canal geral, criado pela migracao 0001 (pesquisa da SPEC-022, R5).
GENERAL_CHANNEL_ID = uuid.UUID("00000000-0000-4000-8000-000000000001")


class ChatMemberModel(Base):
    """Situacao e lotacao do colaborador, copiadas do Servico de Usuarios."""

    __tablename__ = "chat_members"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'inactive')", name="ck_chat_members_status"
        ),
        # O inativo nao tem lotacao vigente no Chat (contrato, `MemberSyncInput`).
        CheckConstraint(
            "status = 'active' OR property_id IS NULL",
            name="ck_chat_members_inactive_without_property",
        ),
    )

    user_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    property_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    effective_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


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
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    last_activity_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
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
            "left_at IS NULL OR left_at >= joined_at",
            name="ck_participants_period_order",
        ),
        # Limites do periodo por `seq` (SPEC-026, pesquisa R1; migracao chat_s026).
        CheckConstraint(
            "(left_at IS NULL) = (left_seq IS NULL)", name="ck_participants_left_seq"
        ),
        CheckConstraint(
            "left_seq IS NULL OR left_seq >= joined_seq",
            name="ck_participants_seq_order",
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
        # Estado da solicitacao (SPEC-023, migracao chat003).
        CheckConstraint(
            "(request_status IS NULL AND request_status_changed_at IS NULL)"
            " OR (request_status IN ('accepted', 'pending', 'archived', 'deleted')"
            " AND request_status_changed_at IS NOT NULL)",
            name="ck_participants_request_status",
        ),
        Index(
            "ix_participants_request_folder",
            "user_id",
            "request_status",
            "conversation_id",
            postgresql_where=text(
                "left_at IS NULL AND request_status IN ('pending', 'archived')"
            ),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("conversations.id"), nullable=False
    )
    user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    can_publish: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    left_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    left_reason: Mapped[str | None] = mapped_column(String(16), nullable=True)
    removed_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # Ultimo `seq` visto no periodo (SPEC-024, pesquisa R9): so avanca.
    last_read_seq: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=0, server_default=text("0")
    )
    # Ate onde a entrega implicita e a leitura gravaram recibos (SPEC-025, R2 e R4): so
    # avanca, limitado ao `last_seq`.
    delivered_seq: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=0, server_default=text("0")
    )
    # `last_seq` da conversa na entrada e na saida, gravados dentro da trava da conversa
    # (SPEC-026, pesquisa R1). `left_seq` e nulo no periodo vigente.
    joined_seq: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=0, server_default=text("0")
    )
    left_seq: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    # Estado da conversa 1 pra 1 para este participante (SPEC-023, R4); nulo nos grupos e
    # canais.
    request_status: Mapped[str | None] = mapped_column(String(16), nullable=True)
    request_status_changed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # `seq` da primeira mensagem da solicitacao atual (SPEC-023, R10 e R11).
    request_first_seq: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    # Na participacao da pessoa restrita: quando autorizou o outro lado (SPEC-023, R8).
    continuation_authorized_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class ConversationMuteModel(Base):
    """Silêncio de uma conversa num período de participação (SPEC-028, modelo de dados,
    `conversation_mutes`; migração `chat_s028_silencio`). Vale enquanto `duration` é
    `always` ou `muted_until` está no futuro; o vencido só deixa de valer."""

    __tablename__ = "conversation_mutes"
    __table_args__ = (
        CheckConstraint(
            "duration IN ('eightHours', 'oneWeek', 'always')",
            name="ck_conversation_mutes_duration",
        ),
        CheckConstraint(
            "(duration = 'always') = (muted_until IS NULL)",
            name="ck_conversation_mutes_until",
        ),
        CheckConstraint(
            "muted_until IS NULL OR muted_until > muted_at",
            name="ck_conversation_mutes_order",
        ),
    )

    # Quem sai e volta ganha outro período e começa sem silêncio (pesquisa R1).
    participant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("conversation_participants.id", ondelete="CASCADE"),
        primary_key=True,
    )
    duration: Mapped[str] = mapped_column(String(16), nullable=False)
    muted_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    muted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class NotificationOutboxModel(Base):
    """Pedido de envio de aviso ao Servico de Notificacoes (SPEC-028, modelo de dados,
    `notification_outbox`; migracao `chat_s028_avisos`). Gravado na transacao da mensagem e
    apagado quando o 202 chega; o com mais de 30 dias e apagado pela rotina. Nunca guarda o
    texto da mensagem."""

    __tablename__ = "notification_outbox"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    # A mesma em toda repeticao: o Servico de Notificacoes devolve `duplicate`.
    event_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    # O `NotificationEvent` pronto, conforme o contrato de Notificacoes.
    event: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False
    )
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    next_attempt_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    # So o codigo do erro, sem conteudo.
    last_error: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class MessageModel(Base):
    """Mensagem de texto de uma conversa (modelo de dados da SPEC-024, `messages`)."""

    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint(
            "body IS NULL OR char_length(body) BETWEEN 1 AND 4000",
            name="ck_messages_body_length",
        ),
        CheckConstraint("seq >= 1", name="ck_messages_seq_positive"),
        # SPEC-031 (migracao `chat031`): `kind: text` sempre tem texto.
        CheckConstraint(
            "kind <> 'text' OR body IS NOT NULL", name="ck_messages_text_has_body"
        ),
        # SPEC-031 (T054): exclusao logica, com as tres colunas preenchidas juntas.
        CheckConstraint(
            "(deleted_at IS NULL) = (deleted_by_user_id IS NULL)"
            " AND (deleted_at IS NULL) = (deletion_reason IS NULL)",
            name="ck_messages_deletion_complete",
        ),
        CheckConstraint(
            "deletion_reason IS NULL OR deletion_reason IN ('author', 'moderation')",
            name="ck_messages_deletion_reason",
        ),
        CheckConstraint(
            "deletion_reason <> 'author' OR deleted_by_user_id = author_user_id",
            name="ck_messages_author_deletion_by_author",
        ),
        Index("uq_messages_conversation_seq", "conversation_id", "seq", unique=True),
        Index(
            "uq_messages_author_client_id",
            "author_user_id",
            "client_message_id",
            unique=True,
        ),
        # Lotes do expurgo (SPEC-026, pesquisa R7).
        Index("ix_messages_created_at", "created_at"),
        # SPEC-030 (migracao `chat030`): citar e responder em thread sao excludentes (N6).
        CheckConstraint(
            "reply_to_message_id IS NULL OR thread_root_id IS NULL",
            name="ck_messages_reply_or_thread",
        ),
        CheckConstraint(
            "(kind = 'sticker') = (sticker_id IS NOT NULL)"
            " AND (kind <> 'sticker' OR body IS NULL)",
            name="ck_messages_sticker",
        ),
        CheckConstraint(
            "(kind = 'taskCreated') = (task_id IS NOT NULL)"
            " AND (task_id IS NULL) = (task_title IS NULL)"
            " AND (kind <> 'taskCreated' OR body IS NULL)",
            name="ck_messages_task_notice",
        ),
        CheckConstraint(
            "mentions IS NULL OR kind = 'text'", name="ck_messages_mentions_text"
        ),
        Index(
            "ix_messages_thread",
            "conversation_id",
            "thread_root_id",
            "seq",
            postgresql_where=text("thread_root_id IS NOT NULL"),
        ),
        # SPEC-028 com a SPEC-030 (N7): as respostas em thread que saem do contador de
        # nao lidas, por faixa de `seq` da conversa (migracao `chat_s028_thread`).
        Index(
            "ix_messages_thread_seq",
            "conversation_id",
            "seq",
            postgresql_where=text("thread_root_id IS NOT NULL"),
        ),
        # SPEC-033 (migracao `chat033`): texto buscavel sem espacos nas pontas e o indice
        # GIN parcial de texto completo, sem a excluida (data-model.md; pesquisa R1).
        CheckConstraint(
            "search_text IS NULL OR search_text = btrim(search_text)",
            name="ck_messages_search_text_trimmed",
        ),
        Index(
            "ix_messages_search_text",
            text("to_tsvector('simple'::regconfig, search_text)"),
            postgresql_using="gin",
            postgresql_where=text("deleted_at IS NULL AND search_text IS NOT NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("conversations.id"), nullable=False
    )
    seq: Mapped[int] = mapped_column(BigInteger, nullable=False)
    author_user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    client_message_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    body: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    # Tipo da mensagem (SPEC-031, `MessageKind`), sem `CHECK` da lista (plano, N12).
    kind: Mapped[str] = mapped_column(
        String(32), nullable=False, default="text", server_default=text("'text'")
    )
    # SPEC-031 (T033): hora da ultima edicao, pelo relogio do banco.
    edited_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # SPEC-031 (T054): exclusao logica. `deleted_by_user_id` fica so no banco e na auditoria.
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    deleted_by_user_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    deletion_reason: Mapped[str | None] = mapped_column(String(16), nullable=True)
    # SPEC-030 (modelo de dados, "Colunas novas em `messages`"). Citacao e thread sem chave
    # estrangeira: a citada ou a raiz podem ser expurgadas antes (pesquisa R9).
    # `none_as_null`: sem mencao a coluna fica NULL no SQL, e nao `null` do JSON,
    # para a restricao `ck_messages_mentions_text` valer.
    mentions: Mapped[list[dict[str, object]] | None] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )
    reply_to_message_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    thread_root_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    sticker_id: Mapped[str | None] = mapped_column(String(16), nullable=True)
    task_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    task_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    # SPEC-033: `body` sem formatacao, sem acento e sem caixa (`search_document`); nulo sem
    # texto e na mensagem ainda nao preenchida pela rotina `backfill_search_text`.
    search_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    # SPEC-029: os anexos, na ordem do envio. So leitura: a gravacao e do repositorio dos
    # anexos. `selectin` carrega os anexos de todas as mensagens de uma consulta numa
    # segunda instrucao, para a lista, a busca, as fixadas e os eventos os terem sem
    # consulta por mensagem.
    attachments: Mapped[list[MessageAttachmentModel]] = relationship(
        viewonly=True,
        lazy="selectin",
        order_by="MessageAttachmentModel.position",
    )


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
    # SPEC-027 (ADR-062, item 2): se quem pediu o ticket tinha
    # `chat.restrictedProfiles.contact`; vale para a conexao aberta com ele.
    can_contact_restricted: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )


class PresenceConnectionModel(Base):
    """Conexao aberta ou em carencia, para a presenca (SPEC-027, data-model.md).

    Tabela `UNLOGGED`, criada pela migracao: sem data de entrada nem de saida, so a
    validade da linha (FR-002).
    """

    __tablename__ = "chat_presence_connections"
    __table_args__ = (
        Index("ix_chat_presence_connections_user_expires", "user_id", "expires_at"),
        Index("ix_chat_presence_connections_expires_at", "expires_at"),
        {"prefixes": ["UNLOGGED"]},
    )

    connection_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    instance_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    is_open: Mapped[bool] = mapped_column(Boolean, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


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
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    correlation_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    # Propriedade de destino da transferencia (SPEC-026, pesquisa R5).
    target_property_id: Mapped[str | None] = mapped_column(String(64), nullable=True)


# SPEC-034: mensagens fixadas, favoritas e categorias (migracao chat034). Toda chave para
# `messages.id` usa `ON DELETE CASCADE` (pesquisa da SPEC-034, R9).


class PinnedMessageModel(Base):
    """Mensagem fixada no topo da conversa; vigente com `expires_at` nulo ou no futuro."""

    __tablename__ = "pinned_messages"
    __table_args__ = (
        CheckConstraint(
            "duration IN ('oneDay', 'sevenDays', 'always')",
            name="ck_pinned_messages_duration",
        ),
        CheckConstraint(
            "(duration = 'always') = (expires_at IS NULL)",
            name="ck_pinned_messages_expiry",
        ),
        Index(
            "ix_pinned_messages_conversation_pinned_at",
            "conversation_id",
            text("pinned_at DESC"),
        ),
    )

    message_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("messages.id", ondelete="CASCADE"), primary_key=True
    )
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("conversations.id"), nullable=False
    )
    pinned_by_user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    duration: Mapped[str] = mapped_column(String(16), nullable=False)
    pinned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class FavoriteMessageModel(Base):
    """Favorita pessoal; `conversation_id` e copia da propria `messages`."""

    __tablename__ = "favorite_messages"
    __table_args__ = (Index("ix_favorite_messages_message", "message_id"),)

    user_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    message_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("messages.id", ondelete="CASCADE"), primary_key=True
    )
    conversation_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class MessageCategoryModel(Base):
    """Categoria pessoal de mensagens; o nome repetido e conferido por `name_key`."""

    __tablename__ = "message_categories"
    __table_args__ = (
        CheckConstraint(
            "char_length(name) BETWEEN 1 AND 40",
            name="ck_message_categories_name_length",
        ),
        Index(
            "uq_message_categories_owner_name_key",
            "owner_user_id",
            "name_key",
            unique=True,
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    owner_user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    name_key: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class MessageCategoryMarkModel(Base):
    """Marcacao de uma mensagem numa categoria pessoal."""

    __tablename__ = "message_category_marks"
    __table_args__ = (
        Index("ix_message_category_marks_owner_message", "owner_user_id", "message_id"),
        Index(
            "ix_message_category_marks_owner_category_message",
            "owner_user_id",
            "category_id",
            "message_id",
        ),
        Index("ix_message_category_marks_message", "message_id"),
    )

    category_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("message_categories.id", ondelete="CASCADE"), primary_key=True
    )
    message_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("messages.id", ondelete="CASCADE"), primary_key=True
    )
    owner_user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    conversation_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class LinkPreviewModel(Base):
    """Previa de link (modelo de dados da SPEC-032, `link_previews`; migracao chat032)."""

    __tablename__ = "link_previews"
    __table_args__ = (
        CheckConstraint(
            "status IN ('ready', 'unavailable')", name="ck_link_previews_status"
        ),
        CheckConstraint(
            "status <> 'ready' OR title IS NOT NULL OR description IS NOT NULL"
            " OR image_source_url IS NOT NULL",
            name="ck_link_previews_ready_has_data",
        ),
        CheckConstraint(
            "status = 'ready' OR (title IS NULL AND description IS NULL"
            " AND site_name IS NULL AND image_source_url IS NULL AND message_id IS NULL)",
            name="ck_link_previews_unavailable_empty",
        ),
        Index(
            "uq_link_previews_message_id",
            "message_id",
            unique=True,
            postgresql_where=text("message_id IS NOT NULL"),
        ),
        Index(
            "ix_link_previews_requester_created", "requested_by_user_id", "created_at"
        ),
        Index(
            "ix_link_previews_expires_unattached",
            "expires_at",
            postgresql_where=text("message_id IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    requested_by_user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    title: Mapped[str | None] = mapped_column(Text, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    site_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Endereco da imagem na origem: nunca sai do servidor.
    image_source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    message_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("messages.id", ondelete="CASCADE"), nullable=True
    )


class LinkPreviewImageFetchModel(Base):
    """Imagem da previa buscada na origem, so para o limite por minuto da rota da imagem
    (modelo de dados da SPEC-032, `link_preview_image_fetches`; migracao chat032)."""

    __tablename__ = "link_preview_image_fetches"
    __table_args__ = (
        Index(
            "ix_link_preview_image_fetches_requester_fetched",
            "requested_by_user_id",
            "fetched_at",
        ),
        Index("ix_link_preview_image_fetches_fetched_at", "fetched_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    requested_by_user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class MessageVersionModel(Base):
    """Versao anterior da mensagem editada (modelo de dados da SPEC-031,
    `message_versions`; ADR-059). So inclusao para a aplicacao: nenhuma rota le."""

    __tablename__ = "message_versions"
    __table_args__ = (
        CheckConstraint("version >= 1", name="ck_message_versions_version_positive"),
        Index(
            "uq_message_versions_message_version", "message_id", "version", unique=True
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # O expurgo da mensagem leva as versoes na mesma transacao (ADR-059, item 3).
    message_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("messages.id", ondelete="CASCADE"), nullable=False
    )
    # 1 para o texto original, 2 para o da primeira edicao, e assim por diante.
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    replaced_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    edited_by_user_id: Mapped[str] = mapped_column(String(64), nullable=False)


class MessageReceiptModel(Base):
    """Recibo de entrega e leitura de uma mensagem para um destinatario (modelo de dados da
    SPEC-025, `message_receipts`). So em conversa 1 pra 1 e grupo; `delivered_at` e
    `read_at` nunca mudam depois de gravados."""

    __tablename__ = "message_receipts"
    __table_args__ = (
        CheckConstraint(
            "read_at IS NULL OR read_at >= delivered_at",
            name="ck_message_receipts_read_after_delivery",
        ),
        Index(
            "ix_message_receipts_conversation_recipient",
            "conversation_id",
            "recipient_user_id",
        ),
    )

    # O expurgo da mensagem leva os recibos na mesma transacao (ADR-059, item 3).
    message_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("messages.id", ondelete="CASCADE"), primary_key=True
    )
    recipient_user_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("conversations.id"), nullable=False
    )
    delivered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    read_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class MessageReactionModel(Base):
    """Reacao de uma pessoa a uma mensagem (SPEC-030, `message_reactions`): uma por pessoa
    por mensagem, pela chave (N1). O expurgo da mensagem leva a reacao (`ON DELETE CASCADE`)."""

    __tablename__ = "message_reactions"
    __table_args__ = (
        CheckConstraint(
            "char_length(emoji) BETWEEN 1 AND 16",
            name="ck_message_reactions_emoji_length",
        ),
        Index("ix_message_reactions_message_emoji", "message_id", "emoji"),
        Index(
            "ix_message_reactions_message_created",
            "message_id",
            text("created_at DESC"),
            "user_id",
        ),
    )

    message_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("messages.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    emoji: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class TaskNoticeModel(Base):
    """Aviso "Fulano criou a tarefa X" ja publicado numa conversa (SPEC-030,
    `task_notices`): um por tarefa e conversa (N9)."""

    __tablename__ = "task_notices"
    __table_args__ = (Index("ix_task_notices_message", "message_id"),)

    conversation_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    task_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    message_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("messages.id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class MessageAttachmentModel(Base):
    """Anexo de uma mensagem (SPEC-029, `message_attachments`). O arquivo e do Servico de
    Arquivos; aqui so o `fileId` e o que a mensagem mostra. O expurgo da mensagem leva o
    anexo (`ON DELETE CASCADE`; ADR-059, item 3)."""

    __tablename__ = "message_attachments"
    __table_args__ = (
        UniqueConstraint(
            "message_id", "position", name="uq_message_attachments_message_position"
        ),
        UniqueConstraint(
            "message_id", "file_id", name="uq_message_attachments_message_file"
        ),
        CheckConstraint(
            "position BETWEEN 0 AND 9", name="ck_message_attachments_position"
        ),
        CheckConstraint(
            "type IN ('image', 'document', 'audio')", name="ck_message_attachments_type"
        ),
        CheckConstraint(
            "status IN ('verifying', 'available', 'rejected')",
            name="ck_message_attachments_status",
        ),
        CheckConstraint("size_bytes > 0", name="ck_message_attachments_size"),
        CheckConstraint(
            "name IS NULL OR type = 'document'", name="ck_message_attachments_name"
        ),
        CheckConstraint(
            "(type = 'audio') = (duration_seconds IS NOT NULL)"
            " AND (duration_seconds IS NULL OR duration_seconds BETWEEN 1 AND 300)",
            name="ck_message_attachments_duration",
        ),
        # A rotina `verify_attachments` le so os anexos em verificacao (pesquisa R4).
        Index(
            "ix_message_attachments_verifying",
            "status_changed_at",
            postgresql_where=text("status = 'verifying'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    message_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("messages.id", ondelete="CASCADE"), nullable=False
    )
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    file_id: Mapped[str] = mapped_column(String(64), nullable=False)
    type: Mapped[str] = mapped_column(String(16), nullable=False)
    content_type: Mapped[str] = mapped_column(String(128), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    status_changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class PendingFileUnlinkModel(Base):
    """Desvinculo que o Chat ainda precisa pedir ao Servico de Arquivos (SPEC-029,
    `pending_file_unlinks`; ADR-059, item 4). Sem chave estrangeira para `messages`: a
    mensagem pode ja ter sido expurgada. Nao guarda nome, conteudo nem pessoa."""

    __tablename__ = "pending_file_unlinks"
    __table_args__ = (
        CheckConstraint("attempts >= 0", name="ck_pending_file_unlinks_attempts"),
    )

    file_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    message_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    attempts: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    last_attempt_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
