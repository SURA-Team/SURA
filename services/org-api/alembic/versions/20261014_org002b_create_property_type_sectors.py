"""create property type sectors tables

Revision ID: 20261014_org002b
Revises: 20261014_org002a
Create Date: 2026-10-14 00:00:01.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261014_org002b"
down_revision: str | None = "20261014_org002a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Tipos de propriedade do contrato (`PropertyType`). Cada um comeca sem setor, na versao 1.
PROPERTY_TYPES = ("hotel", "headquarters")


def upgrade() -> None:
    """Cria os vinculos de setores por tipo de propriedade e a versao de cada tipo (TASK-ORG-002)."""

    versions = op.create_table(
        "property_type_sector_versions",
        sa.Column("property_type", sa.String(length=32), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.PrimaryKeyConstraint("property_type"),
    )
    op.create_table(
        "property_type_sectors",
        sa.Column("property_type", sa.String(length=32), nullable=False),
        sa.Column("sector_id", sa.String(length=64), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("property_type", "sector_id"),
    )

    # As linhas de versao ja existem, entao a primeira substituicao de um tipo bloqueia a
    # linha dele em vez de disputar a criacao com outra requisicao.
    op.bulk_insert(
        versions,
        [{"property_type": property_type, "version": 1} for property_type in PROPERTY_TYPES],
    )


def downgrade() -> None:
    """Remove os vinculos e as versoes."""

    op.drop_table("property_type_sectors")
    op.drop_table("property_type_sector_versions")
