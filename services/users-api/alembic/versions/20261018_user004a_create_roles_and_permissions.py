"""create roles, permissions and their links

Revision ID: 20261018_user004a
Revises: 20261015_user003a
Create Date: 2026-10-18 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261018_user004a"
down_revision: str | None = "20261015_user003a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria perfis, permissoes e vinculos e o perfil `admin` (TASK-USER-004, ADR-030)."""

    roles = op.create_table(
        "roles",
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("protected", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("code"),
    )
    op.create_table(
        "permissions",
        sa.Column("code", sa.String(length=150), nullable=False),
        sa.Column("service", sa.String(length=50), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("allowed_scopes", sa.JSON(), nullable=False),
        sa.Column("discontinued", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("code"),
    )
    op.create_index("ix_permissions_service", "permissions", ["service"])
    op.create_table(
        "role_permissions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("role_code", sa.String(length=50), nullable=False),
        sa.Column("permission_code", sa.String(length=150), nullable=False),
        sa.Column("scope", sa.String(length=32), nullable=True),
        sa.ForeignKeyConstraint(["role_code"], ["roles.code"]),
        sa.ForeignKeyConstraint(["permission_code"], ["permissions.code"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "role_code", "permission_code", "scope", postgresql_nulls_not_distinct=True
        ),
    )
    op.create_table(
        "user_roles",
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("role_code", sa.String(length=50), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["role_code"], ["roles.code"]),
        sa.PrimaryKeyConstraint("user_id", "role_code"),
    )

    # O `admin` existe desde a instalacao, sem cadastro (ADR-013 e ADR-030).
    op.bulk_insert(roles, [{"code": "admin", "name": "Administrador", "protected": True}])


def downgrade() -> None:
    """Remove perfis, permissoes e vinculos."""

    op.drop_table("user_roles")
    op.drop_table("role_permissions")
    op.drop_index("ix_permissions_service", table_name="permissions")
    op.drop_table("permissions")
    op.drop_table("roles")
