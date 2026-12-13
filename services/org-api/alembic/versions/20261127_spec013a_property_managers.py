"""property managers

Revision ID: 20261127_spec013a
Revises: 20261202_org052a
Create Date: 2026-11-27 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261127_spec013a"
down_revision: str | None = "20261202_org052a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_PROPERTIES = sa.table(
    "properties",
    sa.column("id", sa.String),
    sa.column("status", sa.String),
    sa.column("manager_id", sa.String),
    sa.column("updated_at", sa.DateTime(timezone=True)),
)
_PROPERTY_MANAGERS = sa.table(
    "property_managers",
    sa.column("property_id", sa.String),
    sa.column("user_id", sa.String),
    sa.column("is_primary", sa.Boolean),
    sa.column("started_at", sa.DateTime(timezone=True)),
)


def upgrade() -> None:
    """Varios responsaveis por propriedade (SPEC-013, ADR-040; data-model.md, "Migracao").

    1. Cria `property_managers`, com no maximo um principal por propriedade, e
       `property_manager_changes`, que guarda o resultado das operacoes internas de
       transferencia e inativacao para a idempotencia (research D5).
    2. Copia o `manager_id` de cada propriedade nao inativa como principal, com o inicio
       igual a `updated_at`. A propriedade inativa fica sem responsaveis (`RN-ORG-40`).
       Vem depois da `20261202_org052a` (SPEC-005), que ja passou a Ativa as propriedades
       em `implementation`; o filtro por "nao inativa" copia o responsavel delas tambem.
    3. Remove `properties.manager_id`.
    """

    op.create_table(
        "property_managers",
        sa.Column("property_id", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("is_primary", sa.Boolean(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["property_id"],
            ["properties.id"],
            name="fk_property_managers_property_id_properties",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("property_id", "user_id"),
    )
    op.create_index("ix_property_managers_user_id", "property_managers", ["user_id"])
    op.create_index(
        "uq_property_managers_primary",
        "property_managers",
        ["property_id"],
        unique=True,
        postgresql_where=sa.text("is_primary"),
        sqlite_where=sa.text("is_primary"),
    )
    op.create_table(
        "property_manager_changes",
        sa.Column("operation_id", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("request_hash", sa.String(length=64), nullable=False),
        sa.Column("result", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("operation_id"),
    )

    op.execute(
        _PROPERTY_MANAGERS.insert().from_select(
            ["property_id", "user_id", "is_primary", "started_at"],
            sa.select(
                _PROPERTIES.c.id,
                _PROPERTIES.c.manager_id,
                sa.true(),
                _PROPERTIES.c.updated_at,
            ).where(
                _PROPERTIES.c.manager_id.is_not(None),
                _PROPERTIES.c.status != "inactive",
            ),
        )
    )

    with op.batch_alter_table("properties") as batch:
        batch.drop_column("manager_id")


def downgrade() -> None:
    """Volta ao responsavel unico, com o principal de cada propriedade.

    Os adicionais se perdem: o `downgrade` so serve para desfazer a implantacao antes de
    haver adicionais (data-model.md, "Migracao"; ADR-040).
    """

    with op.batch_alter_table("properties") as batch:
        batch.add_column(sa.Column("manager_id", sa.String(length=64), nullable=True))

    primary_of_property = (
        sa.select(_PROPERTY_MANAGERS.c.user_id)
        .where(
            _PROPERTY_MANAGERS.c.property_id == _PROPERTIES.c.id,
            _PROPERTY_MANAGERS.c.is_primary.is_(sa.true()),
        )
        .scalar_subquery()
    )
    op.execute(_PROPERTIES.update().values(manager_id=primary_of_property))

    op.drop_table("property_manager_changes")
    op.drop_index("uq_property_managers_primary", table_name="property_managers")
    op.drop_index("ix_property_managers_user_id", table_name="property_managers")
    op.drop_table("property_managers")
