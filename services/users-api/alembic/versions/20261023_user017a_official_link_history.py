"""official link history

Revision ID: 20261023_user017a
Revises: 20261021_user005b
Create Date: 2026-10-23 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261023_user017a"
down_revision: str | None = "20261021_user005b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Historico dos vinculos oficiais encerrados por transferencia (TASK-USER-017).

    Os vinculos anteriores a esta migracao nao tem historico: o vigente continua em
    `user_official_links`.
    """

    op.create_table(
        "user_official_link_history",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("property_id", sa.String(length=64), nullable=False),
        sa.Column("sector_id", sa.String(length=64), nullable=False),
        sa.Column("job_title_id", sa.String(length=64), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_by", sa.String(length=64), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_user_official_link_history_user_id", "user_official_link_history", ["user_id"]
    )


def downgrade() -> None:
    """Remove o historico dos vinculos oficiais."""

    op.drop_index(
        "ix_user_official_link_history_user_id", table_name="user_official_link_history"
    )
    op.drop_table("user_official_link_history")
