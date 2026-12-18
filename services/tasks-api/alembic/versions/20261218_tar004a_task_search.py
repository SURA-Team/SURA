"""texto buscavel e indices da busca de tarefas (SPEC-039)

Revision ID: 20261218_tar004a
Revises: 20261208_tar002a
Create Date: 2026-12-18 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261218_tar004a"
down_revision: str | None = "20261208_tar002a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _postgresql() -> bool:
    return op.get_bind().dialect.name == "postgresql"


def upgrade() -> None:
    """Aplica a secao "Tabela `tasks`: o que muda" do data-model.md da SPEC-039.

    A coluna nasce nula: as tarefas novas e editadas a recebem na gravacao, e as antigas,
    pela rotina `python -m tasks_api.jobs.backfill_search_text`, depois desta migracao. O
    indice de texto so existe no PostgreSQL; o SQLite do teste das migracoes nao tem
    `to_tsvector`. Nenhum `GRANT` novo: os papeis da SPEC-035 valem para a tabela inteira.
    """

    op.add_column("tasks", sa.Column("search_text", sa.Text(), nullable=True))
    if _postgresql():
        op.create_index(
            "ix_tasks_search_text",
            "tasks",
            [sa.text("to_tsvector('simple', search_text)")],
            postgresql_using="gin",
            postgresql_where=sa.text("deleted_at IS NULL AND search_text IS NOT NULL"),
        )
    op.create_index(
        "ix_tasks_assignee_visible",
        "tasks",
        ["assignee_id"],
        postgresql_where=sa.text("deleted_at IS NULL"),
    )


def downgrade() -> None:
    """Remove os indices e a coluna; a busca deixa de existir."""

    op.drop_index("ix_tasks_assignee_visible", table_name="tasks")
    if _postgresql():
        op.drop_index("ix_tasks_search_text", table_name="tasks")
    # O SQLite recria a tabela no `batch` e perde o indice por expressao: ele sai antes e
    # volta depois, como na `tar002a`.
    op.drop_index("ix_tasks_retention", table_name="tasks")
    with op.batch_alter_table("tasks") as batch:
        batch.drop_column("search_text")
    op.create_index(
        "ix_tasks_retention", "tasks", [sa.text("coalesce(deleted_at, completed_at)")]
    )
