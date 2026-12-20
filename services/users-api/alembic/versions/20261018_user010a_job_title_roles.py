"""job title roles

Revision ID: 20261018_user010a
Revises: 20261018_user002a
Create Date: 2026-10-18 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261018_user010a"
down_revision: str | None = "20261018_user002a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Perfis de cada cargo, modelo copiado no convite (TASK-USER-010, ADR-030).

    O cargo pertence a Estrutura Organizacional: aqui fica so o identificador dele.
    """

    op.create_table(
        "job_title_roles",
        sa.Column("job_title_id", sa.String(length=64), nullable=False),
        sa.Column("role_code", sa.String(length=50), nullable=False),
        sa.ForeignKeyConstraint(["role_code"], ["roles.code"]),
        sa.PrimaryKeyConstraint("job_title_id", "role_code"),
    )


def downgrade() -> None:
    """Remove os perfis dos cargos."""

    op.drop_table("job_title_roles")
