"""property sector managers

Revision ID: 20261201_spec009a
Revises: 20261127_spec013a
Create Date: 2026-12-01 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261201_spec009a"
# Depois da SPEC-013, em que esta branch esta empilhada (data-model, "org-api").
down_revision: str | None = "20261127_spec013a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Responsaveis do setor na propriedade (SPEC-009, research D1).

    So acrescenta tabelas: nao altera dado gravado. O par sem linha de versao tem a lista
    vazia na versao 1 (research D2).
    """

    op.create_table(
        "property_sector_manager_versions",
        sa.Column("property_id", sa.String(length=64), nullable=False),
        sa.Column("sector_id", sa.String(length=64), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["property_id"],
            ["properties.id"],
            name="fk_property_sector_manager_versions_property_id_properties",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["sector_id"],
            ["sectors.id"],
            name="fk_property_sector_manager_versions_sector_id_sectors",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("property_id", "sector_id"),
    )
    op.create_table(
        "property_sector_managers",
        sa.Column("property_id", sa.String(length=64), nullable=False),
        sa.Column("sector_id", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("is_primary", sa.Boolean(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("assigned_by", sa.String(length=64), nullable=False),
        sa.ForeignKeyConstraint(
            ["property_id", "sector_id"],
            [
                "property_sector_manager_versions.property_id",
                "property_sector_manager_versions.sector_id",
            ],
            name="fk_property_sector_managers_versions",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("property_id", "sector_id", "user_id"),
    )
    op.create_index(
        "ix_property_sector_managers_user_id", "property_sector_managers", ["user_id"]
    )
    op.create_index(
        "ux_property_sector_managers_primary",
        "property_sector_managers",
        ["property_id", "sector_id"],
        unique=True,
        postgresql_where=sa.text("is_primary"),
        sqlite_where=sa.text("is_primary"),
    )


def downgrade() -> None:
    op.drop_index("ux_property_sector_managers_primary", table_name="property_sector_managers")
    op.drop_index("ix_property_sector_managers_user_id", table_name="property_sector_managers")
    op.drop_table("property_sector_managers")
    op.drop_table("property_sector_manager_versions")
