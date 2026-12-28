"""mensagens, tickets da conexao em tempo real, last_seq e last_read_seq

Revision ID: 20261202_chat002
Revises: 20261201_chat001
Create Date: 2026-12-02 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261202_chat002"
down_revision: str | None = "20261201_chat001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Acrescenta o modelo de dados da SPEC-024 ao banco `sura_chat`."""

    # Ultimo `seq` usado na conversa, atualizado com trava da linha a cada mensagem
    # (pesquisa da SPEC-024, R3).
    op.add_column(
        "conversations",
        sa.Column("last_seq", sa.BigInteger(), server_default=sa.text("0"), nullable=False),
    )
    # Ultimo `seq` visto no periodo (pesquisa R9). Os periodos que ja existem recebem o
    # `last_seq` da conversa, que e 0 antes desta migracao (DEC-017 q3).
    op.add_column(
        "conversation_participants",
        sa.Column(
            "last_read_seq", sa.BigInteger(), server_default=sa.text("0"), nullable=False
        ),
    )
    op.execute(
        "UPDATE conversation_participants AS p SET last_read_seq = c.last_seq"
        " FROM conversations AS c WHERE c.id = p.conversation_id"
    )

    op.create_table(
        "messages",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("conversation_id", sa.Uuid(), nullable=False),
        sa.Column("seq", sa.BigInteger(), nullable=False),
        sa.Column("author_user_id", sa.String(length=64), nullable=False),
        sa.Column("client_message_id", sa.Uuid(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_messages"),
        sa.ForeignKeyConstraint(
            ["conversation_id"], ["conversations.id"], name="fk_messages_conversation"
        ),
        # Ultima barreira do tamanho; espacos e caracteres de controle ficam no dominio
        # (pesquisa R10).
        sa.CheckConstraint(
            "char_length(body) BETWEEN 1 AND 4000", name="ck_messages_body_length"
        ),
        sa.CheckConstraint("seq >= 1", name="ck_messages_seq_positive"),
    )
    op.create_index(
        "uq_messages_conversation_seq", "messages", ["conversation_id", "seq"], unique=True
    )
    # Uma gravacao por mensagem: a mesma tentativa do aparelho nao grava de novo (R4).
    op.create_index(
        "uq_messages_author_client_id",
        "messages",
        ["author_user_id", "client_message_id"],
        unique=True,
    )

    # Ticket de uso unico da conexao em tempo real (ADR-043, item 2; pesquisa R7). So o
    # hash do ticket e gravado.
    op.create_table(
        "realtime_tickets",
        sa.Column("ticket_hash", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("session_id", sa.String(length=128), nullable=False),
        sa.Column("connection_expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("ticket_hash", name="pk_realtime_tickets"),
    )
    op.create_index("ix_realtime_tickets_expires_at", "realtime_tickets", ["expires_at"])


def downgrade() -> None:
    op.drop_index("ix_realtime_tickets_expires_at", table_name="realtime_tickets")
    op.drop_table("realtime_tickets")
    op.drop_index("uq_messages_author_client_id", table_name="messages")
    op.drop_index("uq_messages_conversation_seq", table_name="messages")
    op.drop_table("messages")
    op.drop_column("conversation_participants", "last_read_seq")
    op.drop_column("conversations", "last_seq")
