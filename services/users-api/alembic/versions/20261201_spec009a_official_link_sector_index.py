"""index user_official_links by property and sector

Revision ID: 20261201_spec009a
Revises: 20261029_user032b
Create Date: 2026-12-01 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "20261201_spec009a"
down_revision: str | None = "20261029_user032b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Indice para listar e contar os colaboradores de um setor numa propriedade (SPEC-009, D5).

    So acrescenta um indice: nao altera dado gravado.
    """

    op.create_index(
        "ix_user_official_links_property_sector",
        "user_official_links",
        ["property_id", "sector_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_user_official_links_property_sector", table_name="user_official_links")
