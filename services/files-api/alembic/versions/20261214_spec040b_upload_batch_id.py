"""add files.upload_batch_id

Revision ID: 20261214_spec040b
Revises: 20261214_spec040a
Create Date: 2026-12-14 00:00:01.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261214_spec040b"
down_revision: str | None = "20261214_spec040a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Envio de varios arquivos (`uploadBatchId`, SPEC-040, D17).

    Coluna anulavel, sem preencher dados: os arquivos ja enviados ficam sem envio, e
    cada um e um grupo proprio nos avisos.
    """

    op.add_column("files", sa.Column("upload_batch_id", sa.String(length=36), nullable=True))


def downgrade() -> None:
    op.drop_column("files", "upload_batch_id")
