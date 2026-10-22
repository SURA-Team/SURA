"""recuperacao de senha em tres etapas: password_reset_requests

Revision ID: 20261022_27a
Revises: 20261020_37a
Create Date: 2026-10-22 00:00:00.000000

TASK-AUTH-027, ADR-014. A solicitacao passa a guardar duas credenciais distintas, o
codigo de seis digitos e o `resetToken`, cada uma com hash, validade e situacao de uso
proprios. A tabela do token de link (`password_reset_tokens`) deixa de existir; os
links pendentes deixam de valer, e quem estava no meio do fluxo pede um novo codigo.
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20261022_27a"
down_revision: str | None = "20261020_37a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria password_reset_requests e remove password_reset_tokens."""

    op.create_table(
        "password_reset_requests",
        sa.Column("request_id", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("code_hash", sa.String(length=64), nullable=False),
        sa.Column("code_status", sa.String(length=32), nullable=False),
        sa.Column("code_attempt_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("code_expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("code_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reset_token_hash", sa.String(length=64), nullable=True),
        sa.Column("reset_token_status", sa.String(length=32), nullable=True),
        sa.Column("reset_token_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reset_token_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_reason", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "code_status IN ('ACTIVE', 'USED', 'REVOKED', 'ATTEMPTS_EXCEEDED')",
            name="ck_password_reset_requests_code_status",
        ),
        sa.CheckConstraint(
            "reset_token_status IS NULL OR reset_token_status IN ('ACTIVE', 'USED', 'REVOKED')",
            name="ck_password_reset_requests_reset_token_status",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("request_id"),
        sa.UniqueConstraint("reset_token_hash", name="uq_password_reset_requests_reset_token_hash"),
    )
    op.create_index(
        "ix_password_reset_requests_user_id_requested_at",
        "password_reset_requests",
        ["user_id", "requested_at"],
        unique=False,
    )

    op.drop_index("ix_password_reset_tokens_user_id_status", table_name="password_reset_tokens")
    op.drop_index("ix_password_reset_tokens_user_id", table_name="password_reset_tokens")
    op.drop_index("ix_password_reset_tokens_token_hash", table_name="password_reset_tokens")
    op.drop_index("ix_password_reset_tokens_status", table_name="password_reset_tokens")
    op.drop_index("ix_password_reset_tokens_expires_at", table_name="password_reset_tokens")
    op.drop_table("password_reset_tokens")


def downgrade() -> None:
    """Recria password_reset_tokens vazia e remove password_reset_requests."""

    op.create_table(
        "password_reset_tokens",
        sa.Column("reset_token_id", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_reason", sa.String(length=255), nullable=True),
        sa.Column("attempt_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "status IN ('ACTIVE', 'USED', 'EXPIRED', 'REVOKED')",
            name="ck_password_reset_tokens_status",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("reset_token_id"),
        sa.UniqueConstraint("token_hash", name="uq_password_reset_tokens_token_hash"),
    )
    op.create_index("ix_password_reset_tokens_expires_at", "password_reset_tokens", ["expires_at"])
    op.create_index("ix_password_reset_tokens_status", "password_reset_tokens", ["status"])
    op.create_index("ix_password_reset_tokens_token_hash", "password_reset_tokens", ["token_hash"])
    op.create_index("ix_password_reset_tokens_user_id", "password_reset_tokens", ["user_id"])
    op.create_index(
        "ix_password_reset_tokens_user_id_status",
        "password_reset_tokens",
        ["user_id", "status"],
    )

    op.drop_index(
        "ix_password_reset_requests_user_id_requested_at",
        table_name="password_reset_requests",
    )
    op.drop_table("password_reset_requests")
