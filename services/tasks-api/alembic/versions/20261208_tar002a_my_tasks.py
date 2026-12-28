"""versao, devolucao e indices de Minhas tarefas (SPEC-036)

Revision ID: 20261208_tar002a
Revises: 20261204_tar001a
Create Date: 2026-12-08 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261208_tar002a"
down_revision: str | None = "20261204_tar001a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DONE_TASKS = "status = 'done' AND deleted_at IS NULL"


def upgrade() -> None:
    """Aplica a secao "Tabela `tasks`: o que muda" do data-model.md da SPEC-036.

    As tarefas ja gravadas recebem `version` 1. Nenhum `GRANT` novo: os papeis da
    SPEC-035 ja valem para a tabela inteira.
    """

    # O SQLite do teste de migracoes recria a tabela no `batch` e perde o indice por
    # expressao: ele sai antes e volta depois (D20).
    op.drop_index("ix_tasks_retention", table_name="tasks")
    with op.batch_alter_table("tasks") as batch:
        batch.alter_column("assignee_id", existing_type=sa.String(length=64), nullable=True)
        batch.add_column(
            sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1"))
        )
        batch.add_column(sa.Column("returned_by", sa.String(length=64), nullable=True))
        batch.add_column(sa.Column("returned_at", sa.DateTime(timezone=True), nullable=True))
        batch.add_column(sa.Column("return_reason", sa.String(length=500), nullable=True))
        batch.create_check_constraint(
            "ck_tasks_return_complete",
            "(returned_by IS NULL) = (returned_at IS NULL)"
            " AND (returned_at IS NULL) = (return_reason IS NULL)",
        )
        batch.create_check_constraint(
            "ck_tasks_assignee_or_returned",
            "(assignee_id IS NULL) = (returned_at IS NOT NULL)",
        )
        batch.create_check_constraint(
            "ck_tasks_deletion_reason",
            "deletion_reason IN ('assignee_inactivated', 'deleted_by_creator')",
        )
        batch.create_check_constraint("ck_tasks_version", "version >= 1")
    # A guarda da excluida conta da exclusao, mesmo concluida antes (ADR-046, D24).
    op.create_index(
        "ix_tasks_retention", "tasks", [sa.text("coalesce(deleted_at, completed_at)")]
    )
    op.create_index(
        "ix_tasks_done_assignee",
        "tasks",
        ["assignee_id", sa.text("completed_at DESC")],
        postgresql_where=sa.text(DONE_TASKS),
    )
    op.create_index(
        "ix_tasks_done_created_by",
        "tasks",
        ["created_by", sa.text("completed_at DESC")],
        postgresql_where=sa.text(DONE_TASKS),
    )


def downgrade() -> None:
    """Desfaz tudo; a tarefa sem responsavel volta a quem a criou, antes do `not null`."""

    op.drop_index("ix_tasks_done_created_by", table_name="tasks")
    op.drop_index("ix_tasks_done_assignee", table_name="tasks")
    op.drop_index("ix_tasks_retention", table_name="tasks")
    # Os dados da devolucao saem junto, para as restricoes ainda vigentes aceitarem.
    op.execute(
        "UPDATE tasks SET assignee_id = created_by, returned_by = NULL,"
        " returned_at = NULL, return_reason = NULL WHERE assignee_id IS NULL"
    )
    with op.batch_alter_table("tasks") as batch:
        batch.drop_constraint("ck_tasks_version", type_="check")
        batch.drop_constraint("ck_tasks_deletion_reason", type_="check")
        batch.drop_constraint("ck_tasks_assignee_or_returned", type_="check")
        batch.drop_constraint("ck_tasks_return_complete", type_="check")
        batch.drop_column("return_reason")
        batch.drop_column("returned_at")
        batch.drop_column("returned_by")
        batch.drop_column("version")
        batch.alter_column("assignee_id", existing_type=sa.String(length=64), nullable=False)
    op.create_index(
        "ix_tasks_retention", "tasks", [sa.text("coalesce(completed_at, deleted_at)")]
    )
