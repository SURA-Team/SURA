"""texto buscavel das mensagens e indice de texto completo (SPEC-033)

Revision ID: 20261217_chat033
Revises: 20261210_chat034
Create Date: 2026-12-17 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261217_chat033"
# Ponta das migracoes do chat-api ao implementar (`alembic heads`; T3 do mapa de contrato
# do Chat): quem fizer o segundo merge refaz este `down_revision`.
down_revision: str | None = "20261210_chat034"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Acrescenta `messages.search_text` e o indice GIN parcial (data-model.md; R1).

    So acrescimos, sem preencher nada: a normalizacao fica no codigo (`search_document`),
    e as mensagens ja gravadas sao preenchidas pela rotina `backfill_search_text` depois
    do deploy (pesquisa, R2). Sem extensao do PostgreSQL (ADR-044).
    """

    op.add_column("messages", sa.Column("search_text", sa.Text(), nullable=True))
    op.create_check_constraint(
        "ck_messages_search_text_trimmed",
        "messages",
        "search_text IS NULL OR search_text = btrim(search_text)",
    )
    # Parcial: a mensagem excluida (SPEC-031) sai do indice quando `deleted_at` e gravado,
    # e o `DELETE` do expurgo leva a linha e a entrada (ADR-059, itens 3 e 6).
    op.execute(
        "CREATE INDEX ix_messages_search_text ON messages"
        " USING gin (to_tsvector('simple'::regconfig, search_text))"
        " WHERE deleted_at IS NULL AND search_text IS NOT NULL"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_messages_search_text")
    op.drop_constraint("ck_messages_search_text_trimmed", "messages", type_="check")
    op.drop_column("messages", "search_text")
