"""mensagens fixadas, favoritas, categorias pessoais e marcacoes de categoria

Revision ID: 20261210_chat034
Revises: 20261210_chat_s025_recibos
Create Date: 2026-12-10 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261210_chat034"
# Criada sobre a chat002; no merge com a `dev` (SPEC-031 e SPEC-032), o `down_revision`
# passou a ser a chat032, e no merge seguinte (SPEC-023, SPEC-025 e SPEC-026), a
# chat_s025_recibos, para ficar uma cabeca so (T3 do plano).
down_revision: str | None = "20261210_chat_s025_recibos"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Acrescenta o modelo de dados da SPEC-034 ao banco `sura_chat`.

    Toda chave para `messages.id` usa `ON DELETE CASCADE`: o expurgo do ADR-059 apaga as
    entradas junto com a mensagem (pesquisa da SPEC-034, R9).
    """

    # Mensagem fixada no topo da conversa (modelo de dados, `pinned_messages`). A fixada
    # vigente e a com `expires_at` nulo ou no futuro; o limite de 3 fica no caso de uso,
    # sob a trava da conversa (pesquisa R3).
    op.create_table(
        "pinned_messages",
        sa.Column("message_id", sa.Uuid(), nullable=False),
        sa.Column("conversation_id", sa.Uuid(), nullable=False),
        sa.Column("pinned_by_user_id", sa.String(length=64), nullable=False),
        sa.Column("duration", sa.String(length=16), nullable=False),
        sa.Column("pinned_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("message_id", name="pk_pinned_messages"),
        sa.ForeignKeyConstraint(
            ["message_id"],
            ["messages.id"],
            name="fk_pinned_messages_message",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["conversation_id"], ["conversations.id"], name="fk_pinned_messages_conversation"
        ),
        sa.CheckConstraint(
            "duration IN ('oneDay', 'sevenDays', 'always')", name="ck_pinned_messages_duration"
        ),
        # `duration` nao e nula, entao os dois lados sao sempre verdadeiros ou falsos: so
        # `always` fica sem prazo, e as demais sempre tem prazo.
        sa.CheckConstraint(
            "(duration = 'always') = (expires_at IS NULL)", name="ck_pinned_messages_expiry"
        ),
    )
    op.create_index(
        "ix_pinned_messages_conversation_pinned_at",
        "pinned_messages",
        ["conversation_id", sa.text("pinned_at DESC")],
    )

    # Favorita pessoal (modelo de dados, `favorite_messages`). `conversation_id` e copia da
    # propria `messages`, para filtrar sem juncao.
    op.create_table(
        "favorite_messages",
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("message_id", sa.Uuid(), nullable=False),
        sa.Column("conversation_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("user_id", "message_id", name="pk_favorite_messages"),
        sa.ForeignKeyConstraint(
            ["message_id"],
            ["messages.id"],
            name="fk_favorite_messages_message",
            ondelete="CASCADE",
        ),
    )
    # Mensagem apagada: o `ON DELETE CASCADE` do expurgo acha as favoritas por aqui, sem
    # varrer a tabela (decisao da Fase 2 do plano).
    op.create_index("ix_favorite_messages_message", "favorite_messages", ["message_id"])

    # Categoria pessoal (modelo de dados, `message_categories`). O nome repetido e
    # conferido pela chave `name_key` (pesquisa R10); o limite de 20 por pessoa fica no
    # caso de uso, sob `pg_advisory_xact_lock` da pessoa.
    op.create_table(
        "message_categories",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_user_id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("name_key", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_message_categories"),
        # Ultima barreira do tamanho; espacos e caracteres de controle ficam no dominio.
        sa.CheckConstraint(
            "char_length(name) BETWEEN 1 AND 40", name="ck_message_categories_name_length"
        ),
    )
    op.create_index(
        "uq_message_categories_owner_name_key",
        "message_categories",
        ["owner_user_id", "name_key"],
        unique=True,
    )

    # Marcacao de categoria (modelo de dados, `message_category_marks`). Excluir a
    # categoria ou a mensagem tira a marcacao (cenario 3.4 e ADR-059).
    op.create_table(
        "message_category_marks",
        sa.Column("category_id", sa.Uuid(), nullable=False),
        sa.Column("message_id", sa.Uuid(), nullable=False),
        sa.Column("owner_user_id", sa.String(length=64), nullable=False),
        sa.Column("conversation_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("category_id", "message_id", name="pk_message_category_marks"),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["message_categories.id"],
            name="fk_message_category_marks_category",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["message_id"],
            ["messages.id"],
            name="fk_message_category_marks_message",
            ondelete="CASCADE",
        ),
    )
    # Marcacoes de uma pagina de mensagens.
    op.create_index(
        "ix_message_category_marks_owner_message",
        "message_category_marks",
        ["owner_user_id", "message_id"],
    )
    # Lista da categoria e filtro da busca da SPEC-033 (pesquisa R11).
    op.create_index(
        "ix_message_category_marks_owner_category_message",
        "message_category_marks",
        ["owner_user_id", "category_id", "message_id"],
    )
    # Mensagem apagada: o `ON DELETE CASCADE` do expurgo acha as marcacoes por aqui.
    op.create_index(
        "ix_message_category_marks_message", "message_category_marks", ["message_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_message_category_marks_message", table_name="message_category_marks")
    op.drop_index(
        "ix_message_category_marks_owner_category_message",
        table_name="message_category_marks",
    )
    op.drop_index(
        "ix_message_category_marks_owner_message", table_name="message_category_marks"
    )
    op.drop_table("message_category_marks")
    op.drop_index("uq_message_categories_owner_name_key", table_name="message_categories")
    op.drop_table("message_categories")
    op.drop_index("ix_favorite_messages_message", table_name="favorite_messages")
    op.drop_table("favorite_messages")
    op.drop_index("ix_pinned_messages_conversation_pinned_at", table_name="pinned_messages")
    op.drop_table("pinned_messages")
