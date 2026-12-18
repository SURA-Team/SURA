"""tipos de documento e audio e indice dos responsaveis pelo envio

Revision ID: 20261209_spec001a
Revises: 20261014_arq002a
Create Date: 2026-12-09 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261209_spec001a"
down_revision: str | None = "20261014_arq002a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Alarga `content_type` e cria o indice de `getFileUploaderOptions` (SPEC-001).

    So acrescimo, sem conversao de dados: o tipo do DOCX tem 71 caracteres (R4), e o
    indice atende o agrupamento por quem enviou (R7).
    """

    with op.batch_alter_table("files") as batch:
        batch.alter_column(
            "content_type",
            existing_type=sa.String(length=32),
            type_=sa.String(length=128),
            existing_nullable=False,
        )
    op.create_index(
        "ix_files_uploaders",
        "files",
        ["status", "purpose", "uploaded_by_id", "uploaded_at"],
        unique=False,
    )


# Tipos que o codigo anterior a SPEC-001 le.
_IMAGE_TYPES = ("image/jpeg", "image/png", "image/webp", "image/heic")


def downgrade() -> None:
    """Remove o indice e volta `content_type` a 32 caracteres.

    Recusa se houver documento ou audio: o codigo anterior nao conhece esses tipos, e a
    busca e as rotinas falhariam ao ler a linha, mesmo que o tipo caiba em 32
    caracteres (como `application/pdf`).
    """

    placeholders = ", ".join(f":tipo{index}" for index in range(len(_IMAGE_TYPES)))
    others = (
        op.get_bind()
        .execute(
            sa.text(f"SELECT COUNT(*) FROM files WHERE content_type NOT IN ({placeholders})"),
            {f"tipo{index}": value for index, value in enumerate(_IMAGE_TYPES)},
        )
        .scalar()
    )
    if others:
        raise RuntimeError(
            f"Reversao recusada: {others} arquivo(s) de documento ou audio, que o codigo "
            "anterior a SPEC-001 nao le."
        )

    op.drop_index("ix_files_uploaders", table_name="files")
    with op.batch_alter_table("files") as batch:
        batch.alter_column(
            "content_type",
            existing_type=sa.String(length=128),
            type_=sa.String(length=32),
            existing_nullable=False,
        )
