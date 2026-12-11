"""pastas, concessoes, acessos de emergencia e historico funcional

Revision ID: 20261210_spec002a
Revises: 20261209_spec001b
Create Date: 2026-12-10 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261210_spec002a"
down_revision: str | None = "20261209_spec001b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_GRANT_TYPE_FIELDS = (
    "(grant_type = 'role' AND role_code IS NOT NULL AND role_code <> 'admin') OR "
    "(grant_type = 'property' AND property_id IS NOT NULL) OR "
    "(grant_type = 'propertySector' AND property_id IS NOT NULL AND sector_id IS NOT NULL) OR "
    "(grant_type = 'user' AND user_id IS NOT NULL AND reason IS NOT NULL "
    "AND expires_at IS NOT NULL)"
)
_ACTIVE_NON_INDIVIDUAL = "revoked_at IS NULL AND grant_type <> 'user'"
_JSON = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def _partial(where: str) -> dict[str, sa.TextClause]:
    return {"postgresql_where": sa.text(where), "sqlite_where": sa.text(where)}


def upgrade() -> None:
    """Acrescenta as tabelas e as colunas da SPEC-002 (`data-model.md`; ADR-054, item 7).

    So acrescimo: os arquivos existentes ficam com `folder_id` nulo, em "Arquivos fora de
    pastas", e com `access_mode = folder`. Nada e movido.
    """

    op.create_table(
        "folders",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("parent_id", sa.String(length=64), sa.ForeignKey("folders.id"), nullable=True),
        sa.Column("owner_property_id", sa.String(length=64), nullable=False),
        sa.Column("owner_sector_id", sa.String(length=64), nullable=True),
        sa.Column("created_by_id", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_by_id", sa.String(length=64), nullable=True),
    )
    op.create_index("ix_folders_parent_id", "folders", ["parent_id"])
    op.create_index("ix_folders_owner_unit", "folders", ["owner_property_id", "owner_sector_id"])
    op.create_index(
        "ux_folders_parent_name",
        "folders",
        ["parent_id", sa.text("lower(name)")],
        unique=True,
        **_partial("parent_id IS NOT NULL AND deleted_at IS NULL"),
    )
    op.create_index(
        "ux_folders_root_name",
        "folders",
        ["owner_property_id", sa.text("coalesce(owner_sector_id, '')"), sa.text("lower(name)")],
        unique=True,
        **_partial("parent_id IS NULL AND deleted_at IS NULL"),
    )

    with op.batch_alter_table("files") as batch:
        batch.add_column(sa.Column("folder_id", sa.String(length=64), nullable=True))
        batch.add_column(
            sa.Column(
                "access_mode",
                sa.String(length=16),
                nullable=False,
                server_default="folder",
            )
        )
        batch.create_foreign_key("fk_files_folder_id_folders", "folders", ["folder_id"], ["id"])
        batch.create_check_constraint("ck_files_access_mode", "access_mode IN ('folder', 'own')")
        batch.create_check_constraint(
            "ck_files_own_needs_folder", "access_mode = 'folder' OR folder_id IS NOT NULL"
        )
    op.create_index("ix_files_folder_id", "files", ["folder_id"])

    op.create_table(
        "access_grants",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("folder_id", sa.String(length=64), sa.ForeignKey("folders.id"), nullable=True),
        sa.Column("file_id", sa.String(length=64), sa.ForeignKey("files.id"), nullable=True),
        sa.Column("grant_type", sa.String(length=16), nullable=False),
        sa.Column("role_code", sa.String(length=64), nullable=True),
        sa.Column("property_id", sa.String(length=64), nullable=True),
        sa.Column("sector_id", sa.String(length=64), nullable=True),
        sa.Column("user_id", sa.String(length=64), nullable=True),
        sa.Column("reason", sa.String(length=500), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("granted_by_id", sa.String(length=64), nullable=False),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_by_id", sa.String(length=64), nullable=True),
        sa.Column("expiry_recorded_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "(folder_id IS NULL) <> (file_id IS NULL)", name="ck_access_grants_single_target"
        ),
        sa.CheckConstraint(_GRANT_TYPE_FIELDS, name="ck_access_grants_type_fields"),
    )
    op.create_index("ix_access_grants_folder_id", "access_grants", ["folder_id"])
    op.create_index("ix_access_grants_file_id", "access_grants", ["file_id"])
    op.create_index("ix_access_grants_role_code", "access_grants", ["role_code"])
    op.create_index(
        "ix_access_grants_property_sector", "access_grants", ["property_id", "sector_id"]
    )
    op.create_index("ix_access_grants_user_id", "access_grants", ["user_id"])
    op.create_index(
        "ux_access_grants_active_target",
        "access_grants",
        [
            sa.text("coalesce(folder_id, '')"),
            sa.text("coalesce(file_id, '')"),
            "grant_type",
            sa.text("coalesce(role_code, '')"),
            sa.text("coalesce(property_id, '')"),
            sa.text("coalesce(sector_id, '')"),
        ],
        unique=True,
        **_partial(_ACTIVE_NON_INDIVIDUAL),
    )

    op.create_table(
        "emergency_accesses",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("folder_id", sa.String(length=64), sa.ForeignKey("folders.id"), nullable=False),
        sa.Column("opened_by_id", sa.String(length=64), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_recorded_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "ix_emergency_accesses_folder_opener",
        "emergency_accesses",
        ["folder_id", "opened_by_id", "expires_at"],
    )

    op.create_table(
        "folder_history",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("folder_id", sa.String(length=64), sa.ForeignKey("folders.id"), nullable=False),
        sa.Column("file_id", sa.String(length=64), nullable=True),
        sa.Column("action", sa.String(length=32), nullable=False),
        sa.Column("actor_id", sa.String(length=64), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("details", _JSON, nullable=False),
    )
    op.create_index("ix_folder_history_folder_id", "folder_history", ["folder_id"])


def downgrade() -> None:
    """Remove o que a SPEC-002 acrescentou.

    Recusa se houver pasta: a reversao apagaria as pastas, as concessoes e o historico
    funcional, e os arquivos perderiam a pasta.
    """

    folders = op.get_bind().execute(sa.text("SELECT COUNT(*) FROM folders")).scalar()
    if folders:
        raise RuntimeError(
            f"Reversao recusada: {folders} pasta(s), que o codigo anterior a SPEC-002 nao le."
        )

    op.drop_index("ix_folder_history_folder_id", table_name="folder_history")
    op.drop_table("folder_history")
    op.drop_index("ix_emergency_accesses_folder_opener", table_name="emergency_accesses")
    op.drop_table("emergency_accesses")
    for index in (
        "ux_access_grants_active_target",
        "ix_access_grants_user_id",
        "ix_access_grants_property_sector",
        "ix_access_grants_role_code",
        "ix_access_grants_file_id",
        "ix_access_grants_folder_id",
    ):
        op.drop_index(index, table_name="access_grants")
    op.drop_table("access_grants")

    op.drop_index("ix_files_folder_id", table_name="files")
    with op.batch_alter_table("files") as batch:
        batch.drop_constraint("ck_files_own_needs_folder", type_="check")
        batch.drop_constraint("ck_files_access_mode", type_="check")
        batch.drop_constraint("fk_files_folder_id_folders", type_="foreignkey")
        batch.drop_column("access_mode")
        batch.drop_column("folder_id")

    for index in (
        "ux_folders_root_name",
        "ux_folders_parent_name",
        "ix_folders_owner_unit",
        "ix_folders_parent_id",
    ):
        op.drop_index(index, table_name="folders")
    op.drop_table("folders")
