"""invitations

Revision ID: 20261020_user005a
Revises: 20261018_user010a
Create Date: 2026-10-20 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261020_user005a"
down_revision: str | None = "20261018_user010a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Dados do convite e envios (TASK-USER-005, ADR-026).

    Os usuarios existentes ficam sem data de admissao nem autor do convite: vieram da
    carga local ou de cadastros anteriores ao convite.
    """

    op.add_column("users", sa.Column("admission_date", sa.Date(), nullable=True))
    op.add_column("users", sa.Column("invited_by", sa.String(length=64), nullable=True))
    op.add_column(
        "users", sa.Column("invitation_sent_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        "users", sa.Column("invitation_expires_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_table(
        "invitation_sends",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("requested_by", sa.String(length=64), nullable=True),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_invitation_sends_user_id", "invitation_sends", ["user_id"])


def downgrade() -> None:
    """Remove os envios e os dados do convite."""

    op.drop_index("ix_invitation_sends_user_id", table_name="invitation_sends")
    op.drop_table("invitation_sends")
    op.drop_column("users", "invitation_expires_at")
    op.drop_column("users", "invitation_sent_at")
    op.drop_column("users", "invited_by")
    op.drop_column("users", "admission_date")
