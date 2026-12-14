"""add operation key, reason and origin to invitation_cancellations

Revision ID: 20261208_user033a
Revises: 20261029_user032b
Create Date: 2026-12-08 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261208_user033a"
down_revision: str | None = "20261029_user032b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Chave, motivo e origem do cancelamento em lote (SPEC-010, D12; ADR-026).

    As colunas sao anulaveis: o cancelamento individual e os registros anteriores nao as
    preenchem. Os indices de `user_official_links` atendem a contagem e o cancelamento por
    setor e por cargo.
    """

    op.add_column(
        "invitation_cancellations", sa.Column("operation_key", sa.String(length=64), nullable=True)
    )
    op.add_column(
        "invitation_cancellations", sa.Column("reason", sa.String(length=64), nullable=True)
    )
    op.add_column(
        "invitation_cancellations",
        sa.Column("origin_operation", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "invitation_cancellations",
        sa.Column("origin_resource_type", sa.String(length=32), nullable=True),
    )
    op.add_column(
        "invitation_cancellations",
        sa.Column("origin_resource_id", sa.String(length=255), nullable=True),
    )
    op.create_index(
        "ix_invitation_cancellations_operation_key_user_id",
        "invitation_cancellations",
        ["operation_key", "user_id"],
        unique=True,
    )
    op.create_index("ix_user_official_links_sector_id", "user_official_links", ["sector_id"])
    op.create_index("ix_user_official_links_job_title_id", "user_official_links", ["job_title_id"])


def downgrade() -> None:
    """Remove os indices e as colunas do cancelamento em lote."""

    op.drop_index("ix_user_official_links_job_title_id", table_name="user_official_links")
    op.drop_index("ix_user_official_links_sector_id", table_name="user_official_links")
    op.drop_index(
        "ix_invitation_cancellations_operation_key_user_id",
        table_name="invitation_cancellations",
    )
    op.drop_column("invitation_cancellations", "origin_resource_id")
    op.drop_column("invitation_cancellations", "origin_resource_type")
    op.drop_column("invitation_cancellations", "origin_operation")
    op.drop_column("invitation_cancellations", "reason")
    op.drop_column("invitation_cancellations", "operation_key")
