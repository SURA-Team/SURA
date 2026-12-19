"""user reactivations

Revision ID: 20261213_user016a
Revises: 20261208_user033a
Create Date: 2026-12-13 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261213_user016a"
down_revision: str | None = "20261208_user033a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Reativacao pendente e concluida de usuario inativo (SPEC-016, ADR-056).

    A concluida e o historico funcional da reativacao (ADR-029). As reativacoes nao
    existiam antes desta migracao: nao ha dado a converter.
    """

    op.create_table(
        "user_reactivations",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("idempotency_key", sa.String(length=255), nullable=False),
        sa.Column("property_id", sa.String(length=64), nullable=False),
        sa.Column("sector_id", sa.String(length=64), nullable=False),
        sa.Column("job_title_id", sa.String(length=64), nullable=False),
        sa.Column("requested_by", sa.String(length=64), nullable=True),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("superseded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("previous_status", sa.String(length=32), nullable=False),
        sa.Column("new_status", sa.String(length=32), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id", "idempotency_key", name="uq_user_reactivations_user_id_idempotency_key"
        ),
    )
    op.create_index("ix_user_reactivations_user_id", "user_reactivations", ["user_id"])


def downgrade() -> None:
    """Remove o registro das reativacoes; os usuarios ja reativados continuam ativos."""

    op.drop_index("ix_user_reactivations_user_id", table_name="user_reactivations")
    op.drop_table("user_reactivations")
