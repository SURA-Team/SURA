"""temporary passwords

Revision ID: 20261020_37a
Revises: 20261020_36a
Create Date: 2026-10-20 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20261020_37a"
# Depois da marcacao de sessao restrita da TASK-AUTH-036, que esta Task preenche.
down_revision: str | None = "20261020_36a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria a senha temporaria do convite e permite credencial sem senha definitiva.

    O convidado ganha a linha em `users` na emissao, sem senha definitiva, para que as
    sessoes abertas com a senha temporaria possam referencia-lo (ADR-026, TASK-AUTH-037).
    """

    op.alter_column("users", "password_hash", existing_type=sa.String(length=255), nullable=True)
    op.create_table(
        "temporary_passwords",
        sa.Column("temporary_password_id", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("idempotency_key", sa.String(length=255), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("invalidated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("invalidation_reason", sa.String(length=64), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("temporary_password_id"),
        sa.UniqueConstraint("user_id", "idempotency_key", name="uq_temporary_passwords_user_key"),
    )
    op.create_index(
        "ix_temporary_passwords_user_id", "temporary_passwords", ["user_id"], unique=False
    )


def downgrade() -> None:
    """Remove a senha temporaria. O convidado sem senha definitiva perde a credencial."""

    op.drop_index("ix_temporary_passwords_user_id", table_name="temporary_passwords")
    op.drop_table("temporary_passwords")
    op.execute("DELETE FROM users WHERE password_hash IS NULL")
    op.alter_column("users", "password_hash", existing_type=sa.String(length=255), nullable=False)
