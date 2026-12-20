"""add scan requested at

Revision ID: 20261014_arq002a
Revises: 20261012_arq001b
Create Date: 2026-10-14 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261014_arq002a"
down_revision: str | None = "20261012_arq001b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Registra quando a varredura do ADR-023 foi pedida (TASK-ARQ-002)."""

    op.add_column(
        "files",
        sa.Column("scan_requested_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        op.f("ix_files_scan_requested_at"), "files", ["scan_requested_at"], unique=False
    )


def downgrade() -> None:
    """Remove o instante do pedido de varredura."""

    op.drop_index(op.f("ix_files_scan_requested_at"), table_name="files")
    with op.batch_alter_table("files") as batch:
        batch.drop_column("scan_requested_at")
