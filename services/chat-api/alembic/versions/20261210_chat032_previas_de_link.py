"""previas de link (link_previews e link_preview_image_fetches)

Revision ID: 20261210_chat032
Revises: 20261210_chat031
Create Date: 2026-12-10 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# SPEC-032, T049 (modelo de dados; pesquisa R11). Nasceu da `chat002`, como a SPEC-023 e a
# SPEC-031; no merge da SPEC-031 na branch, passou a vir depois da `chat031` (plano, T3).
revision: str = "20261210_chat032"
down_revision: str | None = "20261210_chat031"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Acrescenta as tabelas `link_previews` e `link_preview_image_fetches` da SPEC-032 ao
    banco `sura_chat`."""

    op.create_table(
        "link_previews",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("requested_by_user_id", sa.String(length=64), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("title", sa.Text(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("site_name", sa.Text(), nullable=True),
        # Endereco da imagem na origem: nunca sai do servidor (a API devolve `hasImage`).
        sa.Column("image_source_url", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("message_id", sa.Uuid(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_link_previews"),
        # A previa sai com a mensagem (expurgo da SPEC-026, ADR-059).
        sa.ForeignKeyConstraint(
            ["message_id"],
            ["messages.id"],
            name="fk_link_previews_message",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "status IN ('ready', 'unavailable')", name="ck_link_previews_status"
        ),
        # A pronta tem titulo, descricao ou imagem.
        sa.CheckConstraint(
            "status <> 'ready' OR title IS NOT NULL OR description IS NOT NULL"
            " OR image_source_url IS NOT NULL",
            name="ck_link_previews_ready_has_data",
        ),
        # A indisponivel nao guarda dados e nunca entra em mensagem.
        sa.CheckConstraint(
            "status = 'ready' OR (title IS NULL AND description IS NULL"
            " AND site_name IS NULL AND image_source_url IS NULL AND message_id IS NULL)",
            name="ck_link_previews_unavailable_empty",
        ),
    )
    # Uma previa por mensagem.
    op.create_index(
        "uq_link_previews_message_id",
        "link_previews",
        ["message_id"],
        unique=True,
        postgresql_where=sa.text("message_id IS NOT NULL"),
    )
    # Limite de pedidos por colaborador por minuto (N6).
    op.create_index(
        "ix_link_previews_requester_created",
        "link_previews",
        ["requested_by_user_id", "created_at"],
    )
    # Limpeza das nao usadas pela rotina `chat-member-reconciliation` (N13).
    op.create_index(
        "ix_link_previews_expires_unattached",
        "link_previews",
        ["expires_at"],
        postgresql_where=sa.text("message_id IS NULL"),
    )

    # Imagens buscadas na origem por `getLinkPreviewImage`, so para o limite por
    # colaborador por minuto (decisao da Tech Lead de 2026-12-14). Nao guarda endereco
    # nem previa; a rotina `chat-member-reconciliation` apaga as fora da janela.
    op.create_table(
        "link_preview_image_fetches",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("requested_by_user_id", sa.String(length=64), nullable=False),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_link_preview_image_fetches"),
    )
    # Contagem do limite por colaborador.
    op.create_index(
        "ix_link_preview_image_fetches_requester_fetched",
        "link_preview_image_fetches",
        ["requested_by_user_id", "fetched_at"],
    )
    # Limpeza das fora da janela.
    op.create_index(
        "ix_link_preview_image_fetches_fetched_at",
        "link_preview_image_fetches",
        ["fetched_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_link_preview_image_fetches_fetched_at", table_name="link_preview_image_fetches"
    )
    op.drop_index(
        "ix_link_preview_image_fetches_requester_fetched",
        table_name="link_preview_image_fetches",
    )
    op.drop_table("link_preview_image_fetches")
    op.drop_index("ix_link_previews_expires_unattached", table_name="link_previews")
    op.drop_index("ix_link_previews_requester_created", table_name="link_previews")
    op.drop_index("uq_link_previews_message_id", table_name="link_previews")
    op.drop_table("link_previews")
