"""índice das respostas em thread para o contador de não lidas (ix_messages_thread_seq)

Revision ID: chat_s028_thread
Revises: 20261218_chat030
Create Date: 2026-12-19 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# SPEC-028 com a SPEC-030 (N7): o contador de não lidas desconta as respostas em thread
# da faixa `last_read_seq` a `last_seq`. Só índice, sem mudar dados.
revision: str = "chat_s028_thread"
down_revision: str | None = "20261218_chat030"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria o índice parcial das respostas em thread por conversa e `seq`."""

    op.create_index(
        "ix_messages_thread_seq",
        "messages",
        ["conversation_id", "seq"],
        postgresql_where=sa.text("thread_root_id IS NOT NULL"),
    )


def downgrade() -> None:
    """Remove o índice; o contador continua certo, só mais lento."""

    op.drop_index("ix_messages_thread_seq", table_name="messages")
