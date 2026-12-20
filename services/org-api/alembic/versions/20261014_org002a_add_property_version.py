"""add property version

Revision ID: 20261014_org002a
Revises: 20261013_org009b
Create Date: 2026-10-14 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261014_org002a"
down_revision: str | None = "20261013_org009b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Acrescenta a versao da propriedade para o controle otimista (TASK-ORG-002, ADR-017).

    As propriedades que ja existem comecam na versao 1, pelo valor padrao da coluna.
    """

    op.add_column(
        "properties",
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )


def downgrade() -> None:
    """Remove a versao da propriedade."""

    op.drop_column("properties", "version")
