"""add property normalized name

Revision ID: 20261015_org011a
Revises: 20261014_org004a
Create Date: 2026-10-15 00:00:00.000000
"""

from __future__ import annotations

import unicodedata
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261015_org011a"
down_revision: str | None = "20261014_org004a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _normalize(text: str) -> str:
    """Mesma regra de `normalize_search_text`, copiada aqui para a migration nao depender
    do codigo da aplicacao, que muda com o tempo."""

    decomposed = unicodedata.normalize("NFKD", text)
    without_accents = "".join(char for char in decomposed if not unicodedata.combining(char))

    return " ".join(without_accents.casefold().split())


def upgrade() -> None:
    """Acrescenta o nome normalizado da propriedade, usado na busca por nome sem diferenciar
    caixa e acento (TASK-ORG-011, FEAT-ORG-007).

    O PostgreSQL sem extensao nao ignora acentos, entao a busca compara com este valor,
    calculado na gravacao. As propriedades que ja existem sao preenchidas aqui. O valor
    padrao vazio fica na coluna, como na versao da propriedade, porque o SQLite dos testes
    nao altera colunas.
    """

    op.add_column(
        "properties",
        sa.Column("normalized_name", sa.String(255), nullable=False, server_default=""),
    )

    connection = op.get_bind()
    rows = connection.execute(sa.text("SELECT id, name FROM properties")).all()
    for property_id, name in rows:
        connection.execute(
            sa.text("UPDATE properties SET normalized_name = :normalized WHERE id = :id"),
            {"normalized": _normalize(name), "id": property_id},
        )



def downgrade() -> None:
    """Remove o nome normalizado da propriedade."""

    op.drop_column("properties", "normalized_name")
