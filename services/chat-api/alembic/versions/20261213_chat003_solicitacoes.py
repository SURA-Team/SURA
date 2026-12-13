"""estado da solicitacao e autorizacao de continuacao na participacao 1 pra 1

Revision ID: 20261213_chat003
Revises: 20261202_chat002
Create Date: 2026-12-13 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261213_chat003"
down_revision: str | None = "20261202_chat002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Acrescenta o modelo de dados da SPEC-023 a `conversation_participants`.

    So acrescimos. As colunas so tem valor nas conversas 1 pra 1; nos grupos e canais
    ficam nulas.
    """

    # Estado da conversa para o participante (pesquisa da SPEC-023, R4).
    op.add_column(
        "conversation_participants",
        sa.Column("request_status", sa.String(length=16), nullable=True),
    )
    op.add_column(
        "conversation_participants",
        sa.Column("request_status_changed_at", sa.DateTime(timezone=True), nullable=True),
    )
    # `seq` da primeira mensagem da solicitacao atual (R10 e R11).
    op.add_column(
        "conversation_participants",
        sa.Column("request_first_seq", sa.BigInteger(), nullable=True),
    )
    # Na participacao da pessoa restrita: quando ela autorizou o outro lado (R8).
    op.add_column(
        "conversation_participants",
        sa.Column("continuation_authorized_at", sa.DateTime(timezone=True), nullable=True),
    )

    # As conversas 1 pra 1 que ja existem ficam aceitas para os dois lados, para nenhuma
    # sair da lista principal (modelo de dados, Migracao).
    op.execute(
        "UPDATE conversation_participants AS p"
        " SET request_status = 'accepted', request_status_changed_at = now()"
        " FROM conversations AS c"
        " WHERE c.id = p.conversation_id AND c.type = 'direct'"
    )

    op.create_check_constraint(
        "ck_participants_request_status",
        "conversation_participants",
        "(request_status IS NULL AND request_status_changed_at IS NULL)"
        " OR (request_status IN ('accepted', 'pending', 'archived', 'deleted')"
        " AND request_status_changed_at IS NOT NULL)",
    )
    # Pastas de Solicitacoes e contador.
    op.create_index(
        "ix_participants_request_folder",
        "conversation_participants",
        ["user_id", "request_status", "conversation_id"],
        postgresql_where=sa.text(
            "left_at IS NULL AND request_status IN ('pending', 'archived')"
        ),
    )


def downgrade() -> None:
    op.drop_index("ix_participants_request_folder", table_name="conversation_participants")
    op.drop_constraint(
        "ck_participants_request_status", "conversation_participants", type_="check"
    )
    op.drop_column("conversation_participants", "continuation_authorized_at")
    op.drop_column("conversation_participants", "request_first_seq")
    op.drop_column("conversation_participants", "request_status_changed_at")
    op.drop_column("conversation_participants", "request_status")
