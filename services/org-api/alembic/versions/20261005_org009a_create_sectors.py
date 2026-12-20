"""create sectors table

Revision ID: 20261005_org009a
Revises: 20261005_org008a
Create Date: 2026-10-05 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261005_org009a"
down_revision: str | None = "20261005_org008a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria a tabela de setores, com nome normalizado unico (TASK-ORG-009).

    A tabela nao tem coluna de presenca: `presence` e derivada dos vinculos de setores por
    tipo de propriedade (ADR-017) e nunca e gravada no setor.
    """

    op.create_table(
        "sectors",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("normalized_name", sa.String(length=255), nullable=False),
        sa.Column("type", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("normalized_name"),
    )
    op.create_index(op.f("ix_sectors_status"), "sectors", ["status"], unique=False)


def downgrade() -> None:
    """Remove a tabela de setores."""

    op.drop_index(op.f("ix_sectors_status"), table_name="sectors")
    op.drop_table("sectors")
