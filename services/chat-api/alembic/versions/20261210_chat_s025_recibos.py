"""recibos de entrega e leitura (message_receipts) e delivered_seq

Revision ID: 20261210_chat_s025_recibos
Revises: chat_s026_historico
Create Date: 2026-12-10 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# SPEC-025, T005 (modelo de dados; pesquisa R4 e R12). O plano (T3) a fazia nascer da
# `chat002`; no merge da `dev` com a SPEC-031 e a SPEC-032, passou a vir depois da
# `chat032`, a cabeca da `dev`, sem migracao de juncao.
revision: str = "20261210_chat_s025_recibos"
down_revision: str | None = "chat_s026_historico"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Acrescenta os recibos da SPEC-025 ao banco `sura_chat`."""

    # Um recibo por mensagem e destinatario, criado na primeira entrega. So em conversa
    # 1 pra 1 e grupo (FR-001, FR-004); a regra fica no `ReceiptService`.
    op.create_table(
        "message_receipts",
        sa.Column("message_id", sa.Uuid(), nullable=False),
        sa.Column("recipient_user_id", sa.String(length=64), nullable=False),
        sa.Column("conversation_id", sa.Uuid(), nullable=False),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint(
            "message_id", "recipient_user_id", name="pk_message_receipts"
        ),
        # O expurgo da mensagem leva os recibos na mesma transacao (ADR-059, item 3).
        sa.ForeignKeyConstraint(
            ["message_id"],
            ["messages.id"],
            name="fk_message_receipts_message",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["conversation_id"],
            ["conversations.id"],
            name="fk_message_receipts_conversation",
        ),
        sa.CheckConstraint(
            "read_at IS NULL OR read_at >= delivered_at",
            name="ck_message_receipts_read_after_delivery",
        ),
    )
    op.create_index(
        "ix_message_receipts_conversation_recipient",
        "message_receipts",
        ["conversation_id", "recipient_user_id"],
    )

    # Ate onde a entrega implicita e a leitura ja gravaram recibos no periodo (pesquisa
    # R2 e R4). Os periodos que ja existem comecam no `last_read_seq`: nenhum recibo e
    # criado para as mensagens anteriores (R12).
    op.add_column(
        "conversation_participants",
        sa.Column(
            "delivered_seq", sa.BigInteger(), server_default=sa.text("0"), nullable=False
        ),
    )
    op.execute("UPDATE conversation_participants SET delivered_seq = last_read_seq")


def downgrade() -> None:
    op.drop_column("conversation_participants", "delivered_seq")
    op.drop_index(
        "ix_message_receipts_conversation_recipient", table_name="message_receipts"
    )
    op.drop_table("message_receipts")
