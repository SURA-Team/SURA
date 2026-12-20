"""anexos das mensagens e desvinculos pendentes (SPEC-029)

Revision ID: 20261217_chat029
Revises: 20261218_chat_s027_presenca
Create Date: 2026-12-17 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261217_chat029"
# Ponta das migracoes do chat-api em 2026-12-20, depois da juncao com a `dev` (SPEC-027,
# SPEC-028, SPEC-030 e SPEC-033 ja la), conferida com `alembic heads` (T001; T3 do mapa de
# contrato do Chat). Se outra migracao entrar antes do merge, quem fizer o segundo merge
# refaz o `down_revision`.
down_revision: str | None = "20261218_chat_s027_presenca"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria `message_attachments` e `pending_file_unlinks` (data-model.md da SPEC-029).

    Nenhuma coluna nova em `messages`: o `kind` ja aceita qualquer valor (plano da
    SPEC-031, N12) e o `body` fica nulo em `document` e `audio`. O anexo sai com a
    mensagem no expurgo (`ON DELETE CASCADE`; ADR-059, item 3); o desvinculo pendente nao
    tem chave estrangeira, porque sobrevive a mensagem expurgada (ADR-059, item 4).
    """

    op.create_table(
        "message_attachments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("message_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("file_id", sa.String(length=64), nullable=False),
        sa.Column("type", sa.String(length=16), nullable=False),
        sa.Column("content_type", sa.String(length=128), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=True),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column(
            "status_changed_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id", name="pk_message_attachments"),
        sa.ForeignKeyConstraint(
            ["message_id"],
            ["messages.id"],
            name="fk_message_attachments_message",
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint(
            "message_id", "position", name="uq_message_attachments_message_position"
        ),
        sa.UniqueConstraint(
            "message_id", "file_id", name="uq_message_attachments_message_file"
        ),
        sa.CheckConstraint(
            "position BETWEEN 0 AND 9", name="ck_message_attachments_position"
        ),
        sa.CheckConstraint(
            "type IN ('image', 'document', 'audio')", name="ck_message_attachments_type"
        ),
        sa.CheckConstraint(
            "status IN ('verifying', 'available', 'rejected')",
            name="ck_message_attachments_status",
        ),
        sa.CheckConstraint("size_bytes > 0", name="ck_message_attachments_size"),
        # `name` so no documento; `duration_seconds` so e obrigatoria no audio, de 1 a 300.
        sa.CheckConstraint(
            "name IS NULL OR type = 'document'", name="ck_message_attachments_name"
        ),
        sa.CheckConstraint(
            "(type = 'audio') = (duration_seconds IS NOT NULL)"
            " AND (duration_seconds IS NULL OR duration_seconds BETWEEN 1 AND 300)",
            name="ck_message_attachments_duration",
        ),
    )
    # A rotina `verify_attachments` le so os anexos em verificacao (pesquisa R4).
    op.create_index(
        "ix_message_attachments_verifying",
        "message_attachments",
        ["status_changed_at"],
        postgresql_where=sa.text("status = 'verifying'"),
    )

    op.create_table(
        "pending_file_unlinks",
        sa.Column("file_id", sa.String(length=64), nullable=False),
        # Sem chave estrangeira: a mensagem pode ja ter sido expurgada.
        sa.Column("message_id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "attempts", sa.Integer(), nullable=False, server_default=sa.text("0")
        ),
        sa.Column("last_attempt_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint(
            "file_id", "message_id", name="pk_pending_file_unlinks"
        ),
        sa.CheckConstraint("attempts >= 0", name="ck_pending_file_unlinks_attempts"),
    )


def downgrade() -> None:
    op.drop_table("pending_file_unlinks")
    op.drop_index("ix_message_attachments_verifying", table_name="message_attachments")
    op.drop_table("message_attachments")
