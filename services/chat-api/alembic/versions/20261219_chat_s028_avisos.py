"""pedido de envio dos avisos do Chat ao Serviço de Notificações (notification_outbox)

Revision ID: chat_s028_avisos
Revises: chat_s028_silencio
Create Date: 2026-12-19 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# SPEC-028, T032 (modelo de dados, `notification_outbox`; pesquisa R4, decisão D4). Mesma
# forma da tabela do files-api e do users-api (SPEC-040, D3).
revision: str = "chat_s028_avisos"
down_revision: str | None = "chat_s028_silencio"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria `notification_outbox`: o aviso gravado na transação da mensagem.

    Só acréscimo, sem preencher dados. O pedido aceito é apagado; o com mais de 30 dias,
    também. Guarda identificadores e o nome da conversa, nunca o texto da mensagem.
    """

    op.create_table(
        "notification_outbox",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("event_key", sa.String(length=128), nullable=False),
        sa.Column(
            "event",
            sa.JSON().with_variant(postgresql.JSONB(), "postgresql"),
            nullable=False,
        ),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_error", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("event_key", name="uq_notification_outbox_event_key"),
    )
    op.create_index(
        "ix_notification_outbox_next_attempt_at",
        "notification_outbox",
        ["next_attempt_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_notification_outbox_next_attempt_at", table_name="notification_outbox")
    op.drop_table("notification_outbox")
