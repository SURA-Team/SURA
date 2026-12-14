"""historico persistente: limites dos periodos por seq, aviso de propriedade inativada,
propriedade de destino da transferencia e indice do expurgo

Revision ID: chat_s026_historico
Revises: 20261202_chat002
Create Date: 2026-12-10 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "chat_s026_historico"
down_revision: str | None = "20261202_chat002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Acoes do historico antes desta migracao (chat001) e com a acao nova da SPEC-026.
_HISTORY_ACTIONS = (
    "'conversationCreated', 'participantAdded', 'participantRemoved', "
    "'participantLeft', 'participantJoined', 'participantDeparted', 'ownerChanged', "
    "'publisherGranted', 'publisherRevoked'"
)
_HISTORY_ACTIONS_S026 = _HISTORY_ACTIONS + ", 'propertyInactivated'"


def upgrade() -> None:
    """Acrescenta o modelo de dados da SPEC-026 ao banco `sura_chat` (data-model.md)."""

    # Limites do periodo por `seq` (pesquisa da SPEC-026, R1): a mensagem e visivel no
    # periodo quando `seq > joined_seq` e (`left_seq` nulo ou `seq <= left_seq`).
    op.add_column(
        "conversation_participants",
        sa.Column("joined_seq", sa.BigInteger(), server_default=sa.text("0"), nullable=False),
    )
    op.add_column(
        "conversation_participants",
        sa.Column("left_seq", sa.BigInteger(), nullable=True),
    )
    # Preenchimento dos periodos que ja existem pela regra que valia ate aqui (filtro por
    # data da SPEC-024): entrada = maior `seq` gravado antes da entrada (0 sem mensagem);
    # saida = maior `seq` gravado ate a saida (o `joined_seq` sem mensagem).
    op.execute(
        """
        UPDATE conversation_participants AS p
        SET joined_seq = COALESCE(
            (SELECT max(m.seq) FROM messages AS m
             WHERE m.conversation_id = p.conversation_id AND m.created_at < p.joined_at),
            0
        )
        """
    )
    op.execute(
        """
        UPDATE conversation_participants AS p
        SET left_seq = GREATEST(
            p.joined_seq,
            COALESCE(
                (SELECT max(m.seq) FROM messages AS m
                 WHERE m.conversation_id = p.conversation_id AND m.created_at <= p.left_at),
                0
            )
        )
        WHERE p.left_at IS NOT NULL
        """
    )
    op.create_check_constraint(
        "ck_participants_left_seq",
        "conversation_participants",
        "(left_at IS NULL) = (left_seq IS NULL)",
    )
    op.create_check_constraint(
        "ck_participants_seq_order",
        "conversation_participants",
        "left_seq IS NULL OR left_seq >= joined_seq",
    )

    # Aviso de propriedade inativada (R4): so no canal de propriedade.
    op.add_column(
        "conversations",
        sa.Column("property_inactivated_at", sa.DateTime(timezone=True), nullable=True),
    )
    # `channel_kind` e nulo fora dos canais: sem o `IS NOT NULL`, a comparacao daria NULL e o
    # CHECK aceitaria a coluna preenchida num grupo ou numa conversa 1 pra 1.
    op.create_check_constraint(
        "ck_conversations_property_inactivated",
        "conversations",
        "property_inactivated_at IS NULL"
        " OR (channel_kind IS NOT NULL AND channel_kind = 'property')",
    )

    # Propriedade de destino da transferencia (R5) e a acao `propertyInactivated` (R4). A
    # tabela continua so de inclusao (ADR-029): so a definicao muda, nenhuma linha.
    op.add_column(
        "conversation_history",
        sa.Column("target_property_id", sa.String(length=64), nullable=True),
    )
    op.create_check_constraint(
        "ck_history_target_property",
        "conversation_history",
        "target_property_id IS NULL"
        " OR (action = 'participantDeparted' AND reason IS NOT NULL AND reason = 'transfer')",
    )
    op.drop_constraint("ck_history_action", "conversation_history", type_="check")
    op.create_check_constraint(
        "ck_history_action",
        "conversation_history",
        f"action IN ({_HISTORY_ACTIONS_S026})",
    )

    # Escolha dos lotes do expurgo (R7).
    op.create_index("ix_messages_created_at", "messages", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_messages_created_at", table_name="messages")

    # Com algum `propertyInactivated` gravado, a restricao antiga falha: o historico nao
    # aceita exclusao (ADR-029), e a descida para em vez de apagar o aviso.
    op.drop_constraint("ck_history_action", "conversation_history", type_="check")
    op.create_check_constraint(
        "ck_history_action",
        "conversation_history",
        f"action IN ({_HISTORY_ACTIONS})",
    )
    op.drop_constraint("ck_history_target_property", "conversation_history", type_="check")
    op.drop_column("conversation_history", "target_property_id")

    op.drop_constraint("ck_conversations_property_inactivated", "conversations", type_="check")
    op.drop_column("conversations", "property_inactivated_at")

    op.drop_constraint("ck_participants_seq_order", "conversation_participants", type_="check")
    op.drop_constraint("ck_participants_left_seq", "conversation_participants", type_="check")
    op.drop_column("conversation_participants", "left_seq")
    op.drop_column("conversation_participants", "joined_seq")
