"""finalidade propria da foto da propriedade

Revision ID: 20261209_spec001b
Revises: 20261209_spec001a
Create Date: 2026-12-09 00:00:01.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261209_spec001b"
down_revision: str | None = "20261209_spec001a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Troca para `propertyPhoto` os arquivos `general` com vinculo `property`.

    D1 da SPEC-001, na revisao de 2026-12-09 do ADR-015: `general` passa a ser so a
    biblioteca de arquivos, e a foto da propriedade ganha finalidade propria.
    """

    op.execute(
        "UPDATE files SET purpose = 'propertyPhoto' "
        "WHERE purpose = 'general' AND EXISTS ("
        "SELECT 1 FROM file_links "
        "WHERE file_links.file_id = files.id AND file_links.resource_type = 'property')"
    )


def downgrade() -> None:
    """Volta a foto da propriedade a `general`, como era antes da SPEC-001.

    Recusa se houver anexo do Chat: o codigo anterior nao conhece a finalidade
    `chatAttachment`, e a busca e as rotinas falhariam ao ler a linha.
    """

    attachments = (
        op.get_bind()
        .execute(sa.text("SELECT COUNT(*) FROM files WHERE purpose = 'chatAttachment'"))
        .scalar()
    )
    if attachments:
        raise RuntimeError(
            f"Reversao recusada: {attachments} arquivo(s) com a finalidade chatAttachment, "
            "que o codigo anterior a SPEC-001 nao le."
        )
    op.execute("UPDATE files SET purpose = 'general' WHERE purpose = 'propertyPhoto'")
