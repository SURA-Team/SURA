"""add birth_date column to users

Revision ID: 20261029_user032b
Revises: 20261029_user032a
Create Date: 2026-10-29 00:00:01.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261029_user032b"
down_revision: str | None = "20261029_user032a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Data de nascimento do usuario, editavel em `updateMyProfile` (TASK-USER-032)."""

    op.add_column("users", sa.Column("birth_date", sa.Date(), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "birth_date")
