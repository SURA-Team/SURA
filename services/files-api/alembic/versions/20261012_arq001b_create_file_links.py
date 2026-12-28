"""create file links and orphan window

Revision ID: 20261012_arq001b
Revises: 20261010_arq001a
Create Date: 2026-10-12 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261012_arq001b"
down_revision: str | None = "20261010_arq001a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria os vinculos e o inicio da janela do orfao do ADR-015 (TASK-ARQ-001)."""

    # Registros ja existentes comecam a janela na criacao, como os novos.
    op.add_column(
        "files",
        sa.Column("unlinked_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.execute("UPDATE files SET unlinked_at = uploaded_at")
    with op.batch_alter_table("files") as batch:
        batch.alter_column("unlinked_at", nullable=False)
    op.create_index(op.f("ix_files_unlinked_at"), "files", ["unlinked_at"], unique=False)

    op.create_table(
        "file_links",
        sa.Column("file_id", sa.String(length=64), nullable=False),
        sa.Column("resource_type", sa.String(length=64), nullable=False),
        sa.Column("resource_id", sa.String(length=128), nullable=False),
        sa.Column("linked_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["file_id"], ["files.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("file_id", "resource_type", "resource_id"),
    )


def downgrade() -> None:
    """Remove os vinculos e o inicio da janela do orfao."""

    op.drop_table("file_links")
    op.drop_index(op.f("ix_files_unlinked_at"), table_name="files")
    with op.batch_alter_table("files") as batch:
        batch.drop_column("unlinked_at")
