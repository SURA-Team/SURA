"""self registration

Revision ID: 20261023_user021a
Revises: 20261023_user017a
Create Date: 2026-10-23 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261023_user021a"
down_revision: str | None = "20261023_user017a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_COLUMNS = (
    ("phone", sa.Text()),
    ("address_postal_code", sa.String(length=8)),
    ("address_street", sa.Text()),
    ("address_number", sa.Text()),
    ("address_complement", sa.Text()),
    ("address_district", sa.Text()),
    ("address_city", sa.Text()),
    ("address_state", sa.String(length=2)),
    ("photo_file_id", sa.String(length=64)),
    ("registered_at", sa.DateTime(timezone=True)),
)


def upgrade() -> None:
    """Dados do autocadastro no usuario (TASK-USER-021). Todos nulos ate a conclusao; o
    CPF e unico entre os usuarios."""

    op.add_column("users", sa.Column("cpf", sa.String(length=11), nullable=True))
    for name, type_ in _COLUMNS:
        op.add_column("users", sa.Column(name, type_, nullable=True))
    op.create_index("ix_users_cpf", "users", ["cpf"], unique=True)


def downgrade() -> None:
    """Remove os dados do autocadastro."""

    op.drop_index("ix_users_cpf", table_name="users")
    with op.batch_alter_table("users") as batch:
        for name, _ in reversed(_COLUMNS):
            batch.drop_column(name)
        batch.drop_column("cpf")
