"""drop email and status from users

Revision ID: 20261018_30a
Revises: 20261016_34a
Create Date: 2026-10-18 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20261018_30a"
down_revision: str | None = "20261016_34a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Remove e-mail e situacao, que passam ao Servico de Usuarios (ADR-025, TASK-AUTH-030).

    Ficam o identificador, o hash da senha, as datas e, temporariamente, os papeis.
    """

    op.drop_index("ix_users_email", table_name="users")
    op.drop_constraint("uq_users_email", "users", type_="unique")
    op.drop_constraint("ck_users_status", "users", type_="check")
    op.drop_column("users", "email")
    op.drop_column("users", "status")


def downgrade() -> None:
    """Recria as colunas, mas nao os dados, que so existem no Servico de Usuarios.

    O e-mail volta preenchido com o identificador, e a situacao, com ATIVO. Os dados
    locais sao ficticios; depois do downgrade, o login exige corrigir o e-mail a mao.
    """

    op.add_column("users", sa.Column("email", sa.String(length=320), nullable=True))
    op.add_column(
        "users",
        sa.Column("status", sa.String(length=32), server_default="ATIVO", nullable=False),
    )
    op.execute("UPDATE users SET email = id")
    op.alter_column("users", "email", nullable=False)
    op.alter_column("users", "status", server_default=None)
    op.create_check_constraint(
        "ck_users_status",
        "users",
        "status IN ('ATIVO', 'INATIVO', 'BLOQUEADO')",
    )
    op.create_unique_constraint("uq_users_email", "users", ["email"])
    op.create_index("ix_users_email", "users", ["email"], unique=False)
