"""reacoes, mencoes, citacao, thread, figurinhas e aviso de tarefa criada

Revision ID: 20261218_chat030
Revises: chat_s028_avisos
Create Date: 2026-12-18 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261218_chat030"
# Criada sobre a ponta da `dev` em 2026-12-18 (`alembic heads`, T001). No merge da `dev` de
# 2026-12-19, com a SPEC-033 e a SPEC-028 ja na `dev`, passou a vir depois da ultima da
# SPEC-028 (T3 do plano).
down_revision: str | None = "chat_s028_avisos"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Acrescenta o modelo de dados da SPEC-030 ao banco `sura_chat`.

    As tabelas existentes nao perdem coluna nem mudam de tipo. Toda chave para
    `messages.id` usa `ON DELETE CASCADE`: o expurgo do ADR-059 leva as reacoes e o aviso
    de tarefa junto com a mensagem (pesquisa R9). A citacao e a thread nao tem chave
    estrangeira: a mensagem citada ou a raiz podem ser expurgadas antes.
    """

    # Colunas novas de `messages` (modelo de dados, "Colunas novas em `messages`").
    op.add_column("messages", sa.Column("mentions", postgresql.JSONB(), nullable=True))
    op.add_column("messages", sa.Column("reply_to_message_id", sa.Uuid(), nullable=True))
    op.add_column("messages", sa.Column("thread_root_id", sa.Uuid(), nullable=True))
    op.add_column("messages", sa.Column("sticker_id", sa.String(length=16), nullable=True))
    op.add_column("messages", sa.Column("task_id", sa.String(length=64), nullable=True))
    op.add_column("messages", sa.Column("task_title", sa.String(length=200), nullable=True))

    # Citar e responder em thread sao excludentes (N6).
    op.create_check_constraint(
        "ck_messages_reply_or_thread",
        "messages",
        "reply_to_message_id IS NULL OR thread_root_id IS NULL",
    )
    # Figurinha: so o id, sem texto (N8).
    op.create_check_constraint(
        "ck_messages_sticker",
        "messages",
        "(kind = 'sticker') = (sticker_id IS NOT NULL)"
        " AND (kind <> 'sticker' OR body IS NULL)",
    )
    # Aviso de tarefa criada: tarefa e titulo, sem texto (N9).
    op.create_check_constraint(
        "ck_messages_task_notice",
        "messages",
        "(kind = 'taskCreated') = (task_id IS NOT NULL)"
        " AND (task_id IS NULL) = (task_title IS NULL)"
        " AND (kind <> 'taskCreated' OR body IS NULL)",
    )
    # Mencoes so em mensagem de texto (modelo de dados, `messages.mentions`).
    op.create_check_constraint(
        "ck_messages_mentions_text",
        "messages",
        "mentions IS NULL OR kind = 'text'",
    )
    # `listThreadMessages` e a contagem das respostas (modelo de dados, "Indices novos").
    op.create_index(
        "ix_messages_thread",
        "messages",
        ["conversation_id", "thread_root_id", "seq"],
        postgresql_where=sa.text("thread_root_id IS NOT NULL"),
    )

    # Reacao: uma por pessoa por mensagem, garantida pela chave (N1).
    op.create_table(
        "message_reactions",
        sa.Column("message_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("emoji", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("message_id", "user_id", name="pk_message_reactions"),
        sa.ForeignKeyConstraint(
            ["message_id"],
            ["messages.id"],
            name="fk_message_reactions_message",
            ondelete="CASCADE",
        ),
        # Ultima barreira; a regra do emoji fica em `domain/reaction.py`.
        sa.CheckConstraint(
            "char_length(emoji) BETWEEN 1 AND 16", name="ck_message_reactions_emoji_length"
        ),
    )
    # Contagem por emoji de uma pagina de mensagens.
    op.create_index(
        "ix_message_reactions_message_emoji", "message_reactions", ["message_id", "emoji"]
    )
    # Pagina de quem reagiu, da reacao mais recente para a mais antiga.
    op.create_index(
        "ix_message_reactions_message_created",
        "message_reactions",
        ["message_id", sa.text("created_at DESC"), "user_id"],
    )

    # Aviso "Fulano criou a tarefa X": um por tarefa e conversa (N9).
    op.create_table(
        "task_notices",
        sa.Column("conversation_id", sa.Uuid(), nullable=False),
        sa.Column("task_id", sa.String(length=64), nullable=False),
        sa.Column("message_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("conversation_id", "task_id", name="pk_task_notices"),
        sa.ForeignKeyConstraint(
            ["message_id"],
            ["messages.id"],
            name="fk_task_notices_message",
            ondelete="CASCADE",
        ),
    )
    op.create_index("ix_task_notices_message", "task_notices", ["message_id"])


def downgrade() -> None:
    op.drop_index("ix_task_notices_message", table_name="task_notices")
    op.drop_table("task_notices")
    op.drop_index("ix_message_reactions_message_created", table_name="message_reactions")
    op.drop_index("ix_message_reactions_message_emoji", table_name="message_reactions")
    op.drop_table("message_reactions")
    op.drop_index("ix_messages_thread", table_name="messages")
    op.drop_constraint("ck_messages_mentions_text", "messages", type_="check")
    op.drop_constraint("ck_messages_task_notice", "messages", type_="check")
    op.drop_constraint("ck_messages_sticker", "messages", type_="check")
    op.drop_constraint("ck_messages_reply_or_thread", "messages", type_="check")
    op.drop_column("messages", "task_title")
    op.drop_column("messages", "task_id")
    op.drop_column("messages", "sticker_id")
    op.drop_column("messages", "thread_root_id")
    op.drop_column("messages", "reply_to_message_id")
    op.drop_column("messages", "mentions")
