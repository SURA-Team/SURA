"""user inactivations and users.created_at

Revision ID: 20261018_user002a
Revises: 20261018_user004a
Create Date: 2026-10-18 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261018_user002a"
down_revision: str | None = "20261018_user004a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Registro da inativacao e data de criacao do usuario (TASK-USER-002).

    A inativacao fica pendente ate a Auth API confirmar a revogacao (`revoked_at`); a
    repeticao reaproveita o mesmo `id` como chave idempotente. Os usuarios existentes,
    ficticios, recebem como `created_at` a data da migracao.
    """

    op.add_column(
        "users",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_table(
        "user_inactivations",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_user_inactivations_user_id", "user_inactivations", ["user_id"])


def downgrade() -> None:
    """Remove o registro da inativacao e a data de criacao."""

    op.drop_index("ix_user_inactivations_user_id", table_name="user_inactivations")
    op.drop_table("user_inactivations")
    op.drop_column("users", "created_at")
