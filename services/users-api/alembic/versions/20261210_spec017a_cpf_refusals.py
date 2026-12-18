"""add cpf refusals window columns to users

Revision ID: 20261210_spec017a
Revises: 20261201_spec009a
Create Date: 2026-12-10 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261210_spec017a"
down_revision: str | None = "20261201_spec009a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Janela do limite de recusas por CPF em uso no autocadastro (ADR-057, SPEC-017).

    Aditiva e sem preencher dados: as colunas nascem vazias. Nenhum CPF recusado e
    guardado.
    """

    op.add_column(
        "users",
        sa.Column(
            "cpf_refusals_count", sa.Integer(), nullable=False, server_default=sa.text("0")
        ),
    )
    op.add_column(
        "users",
        sa.Column("cpf_refusals_window_started_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("users", "cpf_refusals_window_started_at")
    op.drop_column("users", "cpf_refusals_count")
