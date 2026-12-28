"""structure history

Revision ID: 20261213_spec012a
Revises: 20261201_spec009a
Create Date: 2026-12-13 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261213_spec012a"
down_revision: str | None = "20261201_spec009a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLE = "structure_history_entries"
REFUSE_FUNCTION = "refuse_structure_history_change"


def upgrade() -> None:
    """Historico de propriedade, setor, setor na propriedade e cargo (SPEC-012, D1 e D2).

    So acrescenta a tabela: nada e preenchido a partir da auditoria nem da migracao da
    SPEC-005 (ADR-058, item 6).
    """

    op.create_table(
        TABLE,
        sa.Column(
            "sequence",
            sa.BigInteger().with_variant(sa.Integer(), "sqlite"),
            sa.Identity(always=True),
            nullable=False,
        ),
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("target_type", sa.String(length=32), nullable=False),
        sa.Column("property_id", sa.String(length=64), nullable=True),
        sa.Column("sector_id", sa.String(length=64), nullable=True),
        sa.Column("job_title_id", sa.String(length=64), nullable=True),
        sa.Column("action", sa.String(length=32), nullable=False),
        sa.Column("origin", sa.String(length=64), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("actor_id", sa.String(length=64), nullable=False),
        sa.Column("actor_name", sa.Text(), nullable=True),
        sa.Column(
            "changes",
            sa.JSON().with_variant(postgresql.JSONB(), "postgresql"),
            nullable=False,
        ),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "target_type IN ('property', 'propertySector', 'sector', 'jobTitle')",
            name="ck_structure_history_entries_target_type",
        ),
        sa.CheckConstraint(
            "action IN ('created', 'updated', 'inactivated', 'activated', 'managersChanged',"
            " 'linksChanged')",
            name="ck_structure_history_entries_action",
        ),
        sa.CheckConstraint(
            "origin IN ('userTransferred', 'userInactivated', 'propertyInactivated',"
            " 'sectorRemovedFromType', 'propertyTypeSectorsChanged', 'sectorInactivated',"
            " 'parentJobTitleInactivated', 'parentJobTitleDeleted')",
            name="ck_structure_history_entries_origin",
        ),
        sa.CheckConstraint(
            "(target_type = 'property' AND property_id IS NOT NULL"
            " AND sector_id IS NULL AND job_title_id IS NULL)"
            " OR (target_type = 'sector' AND sector_id IS NOT NULL"
            " AND property_id IS NULL AND job_title_id IS NULL)"
            " OR (target_type = 'propertySector' AND property_id IS NOT NULL"
            " AND sector_id IS NOT NULL AND job_title_id IS NULL)"
            " OR (target_type = 'jobTitle' AND job_title_id IS NOT NULL"
            " AND property_id IS NULL AND sector_id IS NULL)",
            name="ck_structure_history_entries_target_keys",
        ),
        sa.PrimaryKeyConstraint("sequence"),
        sa.UniqueConstraint("id"),
    )
    _create_target_index("property", "property", ["property_id"])
    _create_target_index("sector", "sector", ["sector_id"])
    _create_target_index("property_sector", "propertySector", ["property_id", "sector_id"])
    _create_target_index("job_title", "jobTitle", ["job_title_id"])

    if op.get_bind().dialect.name == "postgresql":
        _refuse_changes()


def _create_target_index(suffix: str, target_type: str, keys: list[str]) -> None:
    """Indice parcial do tipo, na ordem da consulta."""

    condition = sa.text(f"target_type = '{target_type}'")
    op.create_index(
        f"ix_{TABLE}_{suffix}",
        TABLE,
        [*keys, sa.text("occurred_at DESC"), sa.text("sequence DESC")],
        postgresql_where=condition,
        sqlite_where=condition,
    )


def _refuse_changes() -> None:
    """Item imutavel (FR-003; ADR-058, itens 2 e 3).

    Hoje a aplicacao e a migracao usam o mesmo papel, dono da tabela, que poderia devolver
    a si o privilegio revogado: quem impede de fato e o gatilho. O papel proprio da
    aplicacao entra com a infraestrutura em Terraform (ADR-024) e deve receber so `SELECT`
    e `INSERT` nesta tabela.
    """

    op.execute(f"REVOKE UPDATE, DELETE, TRUNCATE ON {TABLE} FROM PUBLIC, CURRENT_USER")
    op.execute(
        f"""
        CREATE FUNCTION {REFUSE_FUNCTION}() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION USING MESSAGE =
                'O historico da estrutura organizacional nao pode ser alterado nem excluido.';
        END;
        $$
        """
    )
    op.execute(
        f"CREATE TRIGGER tr_{TABLE}_refuse_row_change BEFORE UPDATE OR DELETE ON {TABLE}"
        f" FOR EACH ROW EXECUTE FUNCTION {REFUSE_FUNCTION}()"
    )
    op.execute(
        f"CREATE TRIGGER tr_{TABLE}_refuse_truncate BEFORE TRUNCATE ON {TABLE}"
        f" FOR EACH STATEMENT EXECUTE FUNCTION {REFUSE_FUNCTION}()"
    )


def downgrade() -> None:
    """Apaga o historico. Serve ao ambiente local e aos testes: em producao, esta migracao
    nao e revertida (SPEC-012, D2)."""

    op.drop_table(TABLE)
    if op.get_bind().dialect.name == "postgresql":
        op.execute(f"DROP FUNCTION {REFUSE_FUNCTION}()")
