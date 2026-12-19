"""add included_in_admin column to permissions

Revision ID: 20261210_spec002a
Revises: 20261214_spec040a
Create Date: 2026-12-10 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261210_spec002a"
down_revision: str | None = "20261214_spec040a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """`includedInAdmin` do catalogo de permissoes (SPEC-002, ADR-054, item 5).

    So acrescenta a coluna. O padrao verdadeiro mantem as permissoes ja registradas no
    acesso implicito do `admin`, como antes.
    """

    op.add_column(
        "permissions",
        sa.Column(
            "included_in_admin",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
    )


def downgrade() -> None:
    op.drop_column("permissions", "included_in_admin")
