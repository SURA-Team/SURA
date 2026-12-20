"""add description column to roles

Revision ID: 20261029_user032a
Revises: 20261023_user021a
Create Date: 2026-10-29 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261029_user032a"
down_revision: str | None = "20261023_user021a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Descricao opcional do perfil, editavel por `createRole` e `updateRole` (TASK-USER-032)."""

    op.add_column("roles", sa.Column("description", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("roles", "description")
