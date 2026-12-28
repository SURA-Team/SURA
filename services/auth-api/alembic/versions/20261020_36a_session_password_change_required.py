"""session password change required

Revision ID: 20261020_36a
Revises: 20261018_30a
Create Date: 2026-10-20 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20261020_36a"
down_revision: str | None = "20261018_30a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Marca na sessao a troca obrigatoria de senha (ADR-026, TASK-AUTH-036).

    As sessoes existentes ficam com `false`: nenhuma foi aberta com senha temporaria.
    """

    op.add_column(
        "sessions",
        sa.Column(
            "password_change_required",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("sessions", "password_change_required")
