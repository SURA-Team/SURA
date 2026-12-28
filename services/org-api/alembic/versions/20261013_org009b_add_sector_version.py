"""add version to sectors

Revision ID: 20261013_org009b
Revises: 20261005_org009a
Create Date: 2026-10-13 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261013_org009b"
down_revision: str | None = "20261005_org009a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Acrescenta a versao do setor, usada no ETag e no If-Match (ADR-017, TASK-ORG-009)."""

    op.add_column(
        "sectors",
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )


def downgrade() -> None:
    """Remove a versao do setor."""

    op.drop_column("sectors", "version")
