"""create devices table and link sessions and refresh tokens to devices

Revision ID: 20260930_16a
Revises: 20260601_15b
Create Date: 2026-09-30 00:00:00.000000

TASK-AUTH-016 (ADR-005): sessoes e refresh tokens passam a ser vinculados ao
dispositivo que fez o login. As colunas device_id sao anulaveis porque registros
anteriores a esta migracao nao tem dispositivo.
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20260930_16a"
down_revision: str | None = "20260601_15b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria a tabela de dispositivos e vincula sessoes e refresh tokens a ela."""

    op.create_table(
        "devices",
        sa.Column("device_id", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("device_identifier", sa.String(length=255), nullable=False),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revocation_reason", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("device_id"),
        sa.UniqueConstraint(
            "user_id",
            "device_identifier",
            name="uq_devices_user_id_device_identifier",
        ),
    )
    op.create_index("ix_devices_user_id", "devices", ["user_id"], unique=False)

    for table_name in ("sessions", "refresh_tokens"):
        op.add_column(table_name, sa.Column("device_id", sa.String(length=64), nullable=True))
        op.create_foreign_key(
            f"fk_{table_name}_device_id_devices",
            table_name,
            "devices",
            ["device_id"],
            ["device_id"],
            ondelete="CASCADE",
        )
        op.create_index(f"ix_{table_name}_device_id", table_name, ["device_id"], unique=False)


def downgrade() -> None:
    """Remove o vinculo com dispositivos e a tabela de dispositivos."""

    for table_name in ("refresh_tokens", "sessions"):
        op.drop_index(f"ix_{table_name}_device_id", table_name=table_name)
        op.drop_constraint(f"fk_{table_name}_device_id_devices", table_name, type_="foreignkey")
        op.drop_column(table_name, "device_id")

    op.drop_index("ix_devices_user_id", table_name="devices")
    op.drop_table("devices")
