"""create sector job titles tables

Revision ID: 20261020_org010a
Revises: 20261020_org015a
Create Date: 2026-10-20 00:00:01.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261020_org010a"
down_revision: str | None = "20261020_org015a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria a lista de cargos de cada setor e a versao dela (TASK-ORG-010)."""

    op.create_table(
        "sector_job_title_versions",
        sa.Column("sector_id", sa.String(length=64), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.ForeignKeyConstraint(
            ["sector_id"],
            ["sectors.id"],
            name="fk_sector_job_title_versions_sector_id_sectors",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("sector_id"),
    )
    op.create_table(
        "sector_job_titles",
        sa.Column("sector_id", sa.String(length=64), nullable=False),
        sa.Column("job_title_id", sa.String(length=64), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["sector_id"],
            ["sectors.id"],
            name="fk_sector_job_titles_sector_id_sectors",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["job_title_id"],
            ["job_titles.id"],
            name="fk_sector_job_titles_job_title_id_job_titles",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("sector_id", "job_title_id"),
    )
    op.create_index(
        "ix_sector_job_titles_job_title_id", "sector_job_titles", ["job_title_id"]
    )


def downgrade() -> None:
    """Remove a lista de cargos dos setores e as versoes."""

    op.drop_index("ix_sector_job_titles_job_title_id", table_name="sector_job_titles")
    op.drop_table("sector_job_titles")
    op.drop_table("sector_job_title_versions")
