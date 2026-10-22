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
SECTOR_INDEX = "ix_property_type_sectors_sector_id"


def upgrade() -> None:
    """Liga `property_type_sectors.sector_id` a `sectors.id` (TASK-ORG-015, ADR-017).

    Ate a TASK-ORG-015 o catalogo de setores do vinculo era vazio e recusava todo
    `sectorId`, entao nao ha vinculo gravado com setor inexistente. Se houver, a criacao
    da chave falha e nada e alterado, em vez de apagar o vinculo em silencio.

    A chave primaria comeca por `property_type`, entao nenhum indice servia as consultas
    so por `sector_id`: a conferencia do `RESTRICT`, os tipos de um setor e a recusa da
    inativacao de setor vinculado. O indice em `sector_id` evita a varredura da tabela.
    """

    with op.batch_alter_table("property_type_sectors") as batch:
        batch.create_foreign_key(
            SECTOR_FOREIGN_KEY,
            "sectors",
            ["sector_id"],
            ["id"],
            ondelete="RESTRICT",
        )
    op.create_index(SECTOR_INDEX, "property_type_sectors", ["sector_id"], unique=False)


def downgrade() -> None:
    """Remove o indice e a chave estrangeira; os vinculos continuam gravados."""

    op.drop_index(SECTOR_INDEX, table_name="property_type_sectors")
    with op.batch_alter_table("property_type_sectors") as batch:
        batch.drop_constraint(SECTOR_FOREIGN_KEY, type_="foreignkey")
