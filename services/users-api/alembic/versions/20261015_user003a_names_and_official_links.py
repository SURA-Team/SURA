"""add user names and official links

Revision ID: 20261015_user003a
Revises: 20261011_user001a
Create Date: 2026-10-15 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261015_user003a"
down_revision: str | None = "20261011_user001a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Nome do autocadastro e vinculo oficial do usuario (TASK-USER-003)."""

    op.add_column("users", sa.Column("first_name", sa.Text(), nullable=True))
    op.add_column("users", sa.Column("last_name", sa.Text(), nullable=True))
    op.create_table(
        "user_official_links",
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("property_id", sa.String(length=64), nullable=False),
        sa.Column("sector_id", sa.String(length=64), nullable=False),
        sa.Column("job_title_id", sa.String(length=64), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("user_id"),
    )
    op.create_index(
        "ix_user_official_links_property_id",
        "user_official_links",
        ["property_id"],
    )


def downgrade() -> None:
    """Remove o vinculo oficial e o nome."""

    op.drop_index("ix_user_official_links_property_id", table_name="user_official_links")
    op.drop_table("user_official_links")
    op.drop_column("users", "last_name")
    op.drop_column("users", "first_name")
