"""presenca das conexoes em tempo real e permissao no ticket (SPEC-027)

Revision ID: 20261218_chat_s027_presenca
Revises: chat_s028_thread
Create Date: 2026-12-18 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261218_chat_s027_presenca"
# Ponta das migracoes do chat-api ao implementar (`alembic heads`; T3 do mapa de contrato
# do Chat): quem fizer o segundo merge refaz este `down_revision`.
down_revision: str | None = "chat_s028_thread"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria `chat_presence_connections` (`UNLOGGED`) e `realtime_tickets.can_contact_restricted`.

    A tabela guarda so a validade de cada conexao aberta ou em carencia, sem data de
    entrada nem de saida (FR-002, SC-002; data-model.md). `UNLOGGED`: uma queda do banco a
    esvazia, e o batimento das instancias a refaz (pesquisa R2). Sem chave estrangeira:
    tabela `UNLOGGED` nao referencia tabela com log.

    A coluna do ticket guarda se quem o pediu tinha `chat.restrictedProfiles.contact`
    (ADR-062, item 2). Padrao `false`, o lado seguro.
    """

    op.execute(
        """
        CREATE UNLOGGED TABLE chat_presence_connections (
            connection_id uuid PRIMARY KEY,
            user_id varchar(64) NOT NULL,
            instance_id uuid NOT NULL,
            is_open boolean NOT NULL,
            expires_at timestamptz NOT NULL
        )
        """
    )
    op.create_index(
        "ix_chat_presence_connections_user_expires",
        "chat_presence_connections",
        ["user_id", "expires_at"],
    )
    op.create_index(
        "ix_chat_presence_connections_expires_at",
        "chat_presence_connections",
        ["expires_at"],
    )
    op.add_column(
        "realtime_tickets",
        sa.Column(
            "can_contact_restricted",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )


def downgrade() -> None:
    op.drop_column("realtime_tickets", "can_contact_restricted")
    op.drop_index(
        "ix_chat_presence_connections_expires_at",
        table_name="chat_presence_connections",
    )
    op.drop_index(
        "ix_chat_presence_connections_user_expires",
        table_name="chat_presence_connections",
    )
    op.drop_table("chat_presence_connections")
