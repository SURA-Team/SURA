"""invitation events and cancellations

Revision ID: 20261021_user005b
Revises: 20261020_user005a
Create Date: 2026-10-21 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261021_user005b"
down_revision: str | None = "20261020_user005a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Historico e cancelamento do convite (TASK-USER-005, ADR-026).

    Os convites da parte 1 ficam sem historico anterior a esta migracao.
    """

    op.create_table(
        "invitation_events",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("type", sa.String(length=16), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("actor_id", sa.String(length=64), nullable=True),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_invitation_events_user_id", "invitation_events", ["user_id"])
    op.create_table(
        "invitation_cancellations",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("requested_by", sa.String(length=64), nullable=True),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_invitation_cancellations_user_id", "invitation_cancellations", ["user_id"]
    )


def downgrade() -> None:
    """Remove o historico e os cancelamentos do convite."""

    op.drop_index("ix_invitation_cancellations_user_id", table_name="invitation_cancellations")
    op.drop_table("invitation_cancellations")
    op.drop_index("ix_invitation_events_user_id", table_name="invitation_events")
    op.drop_table("invitation_events")
