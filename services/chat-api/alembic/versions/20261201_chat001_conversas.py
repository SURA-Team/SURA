"""conversas, participacao, membros e historico do Chat

Revision ID: 20261201_chat001
Revises:
Create Date: 2026-12-01 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261201_chat001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Mesmo valor de `GENERAL_CHANNEL_ID` em `chat_api.infrastructure.database.models`.
GENERAL_CHANNEL_ID = "00000000-0000-4000-8000-000000000001"


def upgrade() -> None:
    """Cria as quatro tabelas do modelo de dados da SPEC-022 e o canal geral."""

    op.create_table(
        "chat_members",
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("property_id", sa.String(length=64), nullable=True),
        sa.Column("effective_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("user_id", name="pk_chat_members"),
        sa.CheckConstraint("status IN ('active', 'inactive')", name="ck_chat_members_status"),
        sa.CheckConstraint(
            "status = 'active' OR property_id IS NULL",
            name="ck_chat_members_inactive_without_property",
        ),
    )

    op.create_table(
        "conversations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("type", sa.String(length=16), nullable=False),
        sa.Column("channel_kind", sa.String(length=16), nullable=True),
        sa.Column("property_id", sa.String(length=64), nullable=True),
        sa.Column("name", sa.Text(), nullable=True),
        sa.Column("direct_key", sa.String(length=129), nullable=True),
        sa.Column("created_by", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_activity_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_message_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_conversations"),
        sa.CheckConstraint("type IN ('direct', 'group', 'channel')", name="ck_conversations_type"),
        # Coerencia entre o tipo e os campos (modelo de dados, `conversations`).
        sa.CheckConstraint(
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
        sa.CheckConstraint(
            "name IS NULL OR (char_length(name) BETWEEN 1 AND 80 AND name = btrim(name))",
            name="ck_conversations_name",
        ),
    )
    # Um canal geral so (FR-004), um canal por propriedade (FR-005) e uma conversa por par
    # (FR-002).
    op.create_index(
        "uq_conversations_general_channel",
        "conversations",
        ["channel_kind"],
        unique=True,
        postgresql_where=sa.text("channel_kind = 'general'"),
    )
    op.create_index(
        "uq_conversations_property_channel",
        "conversations",
        ["property_id"],
        unique=True,
        postgresql_where=sa.text("channel_kind = 'property'"),
    )
    op.create_index(
        "uq_conversations_direct_key",
        "conversations",
        ["direct_key"],
        unique=True,
        postgresql_where=sa.text("type = 'direct'"),
    )
    op.create_index(
        "ix_conversations_last_activity",
        "conversations",
        [sa.text("last_activity_at DESC"), sa.text("id DESC")],
    )

    op.create_table(
        "conversation_participants",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("conversation_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("can_publish", sa.Boolean(), nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("left_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("left_reason", sa.String(length=16), nullable=True),
        sa.Column("removed_by", sa.String(length=64), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_conversation_participants"),
        sa.ForeignKeyConstraint(
            ["conversation_id"],
            ["conversations.id"],
            name="fk_participants_conversation",
        ),
        sa.CheckConstraint("role IN ('owner', 'member')", name="ck_participants_role"),
        sa.CheckConstraint(
            "left_reason IS NULL OR left_reason IN ('left', 'removed', 'transferred', "
            "'inactivated')",
            name="ck_participants_left_reason",
        ),
        sa.CheckConstraint(
            "(left_at IS NULL AND left_reason IS NULL AND removed_by IS NULL)"
            " OR (left_at IS NOT NULL AND left_reason IS NOT NULL)",
            name="ck_participants_period",
        ),
        sa.CheckConstraint(
            "removed_by IS NULL OR left_reason = 'removed'",
            name="ck_participants_removed_by",
        ),
        sa.CheckConstraint(
            "left_at IS NULL OR left_at >= joined_at", name="ck_participants_period_order"
        ),
    )
    # Um periodo vigente por pessoa e conversa e um dono vigente por conversa.
    op.create_index(
        "uq_participants_current_period",
        "conversation_participants",
        ["conversation_id", "user_id"],
        unique=True,
        postgresql_where=sa.text("left_at IS NULL"),
    )
    op.create_index(
        "uq_participants_current_owner",
        "conversation_participants",
        ["conversation_id"],
        unique=True,
        postgresql_where=sa.text("role = 'owner' AND left_at IS NULL"),
    )
    op.create_index(
        "ix_participants_user_left_at",
        "conversation_participants",
        ["user_id", "left_at"],
    )

    op.create_table(
        "conversation_history",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("conversation_id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(length=32), nullable=False),
        sa.Column("actor_user_id", sa.String(length=64), nullable=True),
        sa.Column("subject_user_id", sa.String(length=64), nullable=True),
        sa.Column("reason", sa.String(length=32), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("correlation_id", sa.String(length=128), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_conversation_history"),
        sa.ForeignKeyConstraint(
            ["conversation_id"],
            ["conversations.id"],
            name="fk_history_conversation",
        ),
        sa.CheckConstraint(
            "action IN ('conversationCreated', 'participantAdded', 'participantRemoved', "
            "'participantLeft', 'participantJoined', 'participantDeparted', 'ownerChanged', "
            "'publisherGranted', 'publisherRevoked')",
            name="ck_history_action",
        ),
        sa.CheckConstraint(
            "reason IS NULL OR reason IN ('activation', 'transfer', 'inactivation', "
            "'reactivation', 'ownerLeft', 'ownerInactivated')",
            name="ck_history_reason",
        ),
    )
    op.create_index(
        "ix_history_conversation_occurred",
        "conversation_history",
        ["conversation_id", sa.text("occurred_at DESC"), sa.text("id DESC")],
    )

    # Historico so de inclusao e leitura para o usuario da aplicacao (ADR-029). O usuario
    # da aplicacao e o dono das tabelas, porque aplica as migracoes; o dono pode perder o
    # privilegio, e o REVOKE vale para ele. A funcao de gatilho recusa a alteracao e a
    # exclusao para qualquer usuario, inclusive um superusuario.
    op.execute("REVOKE UPDATE, DELETE, TRUNCATE ON conversation_history FROM CURRENT_USER")
    op.execute("REVOKE UPDATE, DELETE, TRUNCATE ON conversation_history FROM PUBLIC")
    op.execute(
        """
        CREATE FUNCTION conversation_history_append_only() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'conversation_history aceita so inclusao (ADR-029)'
                USING ERRCODE = 'insufficient_privilege';
        END;
        $$
        """
    )
    op.execute(
        "CREATE TRIGGER conversation_history_no_update_delete"
        " BEFORE UPDATE OR DELETE ON conversation_history"
        " FOR EACH ROW EXECUTE FUNCTION conversation_history_append_only()"
    )
    op.execute(
        "CREATE TRIGGER conversation_history_no_truncate"
        " BEFORE TRUNCATE ON conversation_history"
        " FOR EACH STATEMENT EXECUTE FUNCTION conversation_history_append_only()"
    )

    # Canal geral (pesquisa da SPEC-022, R5): uma linha so, criada aqui.
    op.execute(
        sa.text(
            "INSERT INTO conversations (id, type, channel_kind, created_at, last_activity_at)"
            " VALUES (CAST(:id AS uuid), 'channel', 'general', now(), now())"
        ).bindparams(id=GENERAL_CHANNEL_ID)
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS conversation_history_no_truncate ON conversation_history")
    op.execute(
        "DROP TRIGGER IF EXISTS conversation_history_no_update_delete ON conversation_history"
    )
    op.execute("DROP FUNCTION IF EXISTS conversation_history_append_only()")
    op.drop_index("ix_history_conversation_occurred", table_name="conversation_history")
    op.drop_table("conversation_history")
    op.drop_index("ix_participants_user_left_at", table_name="conversation_participants")
    op.drop_index("uq_participants_current_owner", table_name="conversation_participants")
    op.drop_index("uq_participants_current_period", table_name="conversation_participants")
    op.drop_table("conversation_participants")
    op.drop_index("ix_conversations_last_activity", table_name="conversations")
    op.drop_index("uq_conversations_direct_key", table_name="conversations")
    op.drop_index("uq_conversations_property_channel", table_name="conversations")
    op.drop_index("uq_conversations_general_channel", table_name="conversations")
    op.drop_table("conversations")
    op.drop_table("chat_members")
