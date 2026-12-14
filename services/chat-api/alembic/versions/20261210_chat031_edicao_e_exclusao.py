"""tipo da mensagem e texto opcional fora de `kind: text` (SPEC-031)

Revision ID: 20261210_chat031
Revises: 20261202_chat002
Create Date: 2026-12-10 00:00:00.000000

O identificador leva o numero da spec, e nao uma sequencia (pesquisa da SPEC-031, R11; T3
do mapa do Chat): quem fizer o segundo merge sobre a `chat002` refaz o `down_revision`.
As colunas da edicao, da exclusao e a tabela `message_versions` entram nesta mesma
migracao pelas tarefas T033 e T054 da SPEC-031, que esperam o ADR-059.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261210_chat031"
down_revision: str | None = "20261202_chat002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

BODY_LENGTH_CHECK = "ck_messages_body_length"
TEXT_HAS_BODY_CHECK = "ck_messages_text_has_body"


def upgrade() -> None:
    """`messages.kind` e `messages.body` nulo (modelo de dados da SPEC-031)."""

    # Sem `CHECK` da lista de tipos: o dominio recusa o tipo desconhecido, e as specs que
    # acrescentam tipos nao disputam a mesma restricao (plano da SPEC-031, N12). O padrao
    # preenche `text` nas mensagens que ja existem, sem reescrever a tabela.
    op.add_column(
        "messages",
        sa.Column(
            "kind", sa.String(length=32), server_default=sa.text("'text'"), nullable=False
        ),
    )
    op.alter_column("messages", "body", existing_type=sa.Text(), nullable=True)
    # `char_length(NULL)` daria NULL, que o CHECK ja aceitaria; o `IS NULL` explicito deixa
    # a regra legivel e nao depende disso.
    op.drop_constraint(BODY_LENGTH_CHECK, "messages", type_="check")
    op.create_check_constraint(
        BODY_LENGTH_CHECK,
        "messages",
        "body IS NULL OR char_length(body) BETWEEN 1 AND 4000",
    )
    # `kind` nunca e nulo, entao a comparacao sempre da verdadeiro ou falso.
    op.create_check_constraint(
        TEXT_HAS_BODY_CHECK, "messages", "kind <> 'text' OR body IS NOT NULL"
    )


def downgrade() -> None:
    # So desce se todas as mensagens tiverem texto, como na `chat002`.
    op.drop_constraint(TEXT_HAS_BODY_CHECK, "messages", type_="check")
    op.drop_constraint(BODY_LENGTH_CHECK, "messages", type_="check")
    op.create_check_constraint(
        BODY_LENGTH_CHECK, "messages", "char_length(body) BETWEEN 1 AND 4000"
    )
    op.alter_column("messages", "body", existing_type=sa.Text(), nullable=False)
    op.drop_column("messages", "kind")
