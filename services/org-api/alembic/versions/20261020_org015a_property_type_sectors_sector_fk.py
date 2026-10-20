"""property type sectors sector fk

Revision ID: 20261020_org015a
Revises: 20261018_org014a
Create Date: 2026-10-20 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "20261020_org015a"
down_revision: str | None = "20261018_org014a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


SECTOR_FOREIGN_KEY = "fk_property_type_sectors_sector_id_sectors"


def upgrade() -> None:
    """Liga `property_type_sectors.sector_id` a `sectors.id` (TASK-ORG-015, ADR-017).

    Ate a TASK-ORG-015 o catalogo de setores do vinculo era vazio e recusava todo
    `sectorId`, entao nao ha vinculo gravado com setor inexistente. Se houver, a criacao
    da chave falha e nada e alterado, em vez de apagar o vinculo em silencio.
    """

    with op.batch_alter_table("property_type_sectors") as batch:
        batch.create_foreign_key(
            SECTOR_FOREIGN_KEY,
            "sectors",
            ["sector_id"],
            ["id"],
            ondelete="RESTRICT",
        )


def downgrade() -> None:
    """Remove a chave estrangeira; os vinculos continuam gravados."""

    with op.batch_alter_table("property_type_sectors") as batch:
        batch.drop_constraint(SECTOR_FOREIGN_KEY, type_="foreignkey")
