"""job title parent

Revision ID: 20261023_user017b
Revises: 20261022_org019a
Create Date: 2026-10-23 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261023_user017b"
down_revision: str | None = "20261022_org019a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PARENT_FK = "fk_job_titles_parent_job_title_id"


def upgrade() -> None:
    """Cargo superior na arvore de cargos (ADR-030), lido por `getJobTitleAncestors`
    (TASK-USER-017). Os cargos que ja existem ficam no topo (`NULL`), como o cargo novo.

    O batch recria a tabela no SQLite dos testes, que nao acrescenta FK por ALTER.
    """

    with op.batch_alter_table("job_titles") as batch:
        batch.add_column(sa.Column("parent_job_title_id", sa.String(length=64), nullable=True))
        batch.create_foreign_key(
            PARENT_FK, "job_titles", ["parent_job_title_id"], ["id"], ondelete="SET NULL"
        )


def downgrade() -> None:
    """Remove o cargo superior."""

    with op.batch_alter_table("job_titles") as batch:
        batch.drop_constraint(PARENT_FK, type_="foreignkey")
        batch.drop_column("parent_job_title_id")
