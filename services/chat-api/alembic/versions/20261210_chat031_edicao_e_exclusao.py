"""tipo da mensagem, texto opcional fora de `kind: text`, edicao e exclusao (SPEC-031)

Revision ID: 20261210_chat031
Revises: 20261202_chat002
Create Date: 2026-12-10 00:00:00.000000

O identificador leva o numero da spec, e nao uma sequencia (pesquisa da SPEC-031, R11; T3
do mapa do Chat): quem fizer o segundo merge sobre a `chat002` refaz o `down_revision`.
`messages.edited_at` e a tabela `message_versions` entram pela T033 (ADR-059, PR #206);
as colunas e as restricoes da exclusao logica entram pela T054 (ADR-059, item 5).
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
VERSIONS_TABLE = "message_versions"
VERSIONS_UNIQUE_INDEX = "uq_message_versions_message_version"
DELETION_COMPLETE_CHECK = "ck_messages_deletion_complete"
DELETION_REASON_CHECK = "ck_messages_deletion_reason"
AUTHOR_DELETION_CHECK = "ck_messages_author_deletion_by_author"


def upgrade() -> None:
    """`messages.kind`, `messages.body` nulo, edicao e exclusao (modelo de dados da SPEC-031)."""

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

    # SPEC-031 (T033): edicao. Hora da ultima edicao, pelo relogio do banco; nula na
    # mensagem nunca editada.
    op.add_column(
        "messages", sa.Column("edited_at", sa.DateTime(timezone=True), nullable=True)
    )
    # Versao anterior: uma linha por edicao, com o texto substituido (ADR-059, itens 1, 5
    # e 6). So inclusao para a aplicacao; nenhuma rota le. O expurgo da mensagem leva as
    # versoes na mesma transacao (`ON DELETE CASCADE`, ADR-059, item 3).
    op.create_table(
        VERSIONS_TABLE,
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("message_id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("replaced_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("edited_by_user_id", sa.String(length=64), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_message_versions"),
        sa.ForeignKeyConstraint(
            ["message_id"],
            ["messages.id"],
            name="fk_message_versions_message",
            ondelete="CASCADE",
        ),
        # 1 para o texto original, 2 para o da primeira edicao, e assim por diante.
        sa.CheckConstraint("version >= 1", name="ck_message_versions_version_positive"),
    )
    # Uma linha por numero de versao da mensagem; serve tambem a busca do proximo numero.
    op.create_index(
        VERSIONS_UNIQUE_INDEX, VERSIONS_TABLE, ["message_id", "version"], unique=True
    )

    # SPEC-031 (T054): exclusao logica (ADR-059, item 5). `body` e as versoes continuam
    # gravados ate o expurgo; a exclusao so marca quem, quando e por que.
    op.add_column(
        "messages", sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        "messages", sa.Column("deleted_by_user_id", sa.String(length=64), nullable=True)
    )
    op.add_column(
        "messages", sa.Column("deletion_reason", sa.String(length=16), nullable=True)
    )
    # As tres colunas sao preenchidas juntas, ou nenhuma.
    op.create_check_constraint(
        DELETION_COMPLETE_CHECK,
        "messages",
        "(deleted_at IS NULL) = (deleted_by_user_id IS NULL)"
        " AND (deleted_at IS NULL) = (deletion_reason IS NULL)",
    )
    op.create_check_constraint(
        DELETION_REASON_CHECK,
        "messages",
        "deletion_reason IS NULL OR deletion_reason IN ('author', 'moderation')",
    )
    # A exclusao pelo autor e sempre de quem escreveu a mensagem.
    op.create_check_constraint(
        AUTHOR_DELETION_CHECK,
        "messages",
        "deletion_reason <> 'author' OR deleted_by_user_id = author_user_id",
    )


def downgrade() -> None:
    op.drop_constraint(AUTHOR_DELETION_CHECK, "messages", type_="check")
    op.drop_constraint(DELETION_REASON_CHECK, "messages", type_="check")
    op.drop_constraint(DELETION_COMPLETE_CHECK, "messages", type_="check")
    op.drop_column("messages", "deletion_reason")
    op.drop_column("messages", "deleted_by_user_id")
    op.drop_column("messages", "deleted_at")
    op.drop_index(VERSIONS_UNIQUE_INDEX, table_name=VERSIONS_TABLE)
    op.drop_table(VERSIONS_TABLE)
    op.drop_column("messages", "edited_at")
    # So desce se todas as mensagens tiverem texto, como na `chat002`.
    op.drop_constraint(TEXT_HAS_BODY_CHECK, "messages", type_="check")
    op.drop_constraint(BODY_LENGTH_CHECK, "messages", type_="check")
    op.create_check_constraint(
        BODY_LENGTH_CHECK, "messages", "char_length(body) BETWEEN 1 AND 4000"
    )
    op.alter_column("messages", "body", existing_type=sa.Text(), nullable=False)
    op.drop_column("messages", "kind")
