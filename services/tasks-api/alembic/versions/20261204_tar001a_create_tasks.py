"""tarefas e historico da tarefa (SPEC-035)

Revision ID: 20261204_tar001a
Revises:
Create Date: 2026-12-04 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261204_tar001a"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Permissoes de cada papel (data-model.md, "Papeis de banco"). O dono `sura_tarefas`
# roda as migracoes; o historico so recebe inclusao do servico (D12 e ADR-029).
TABLE_GRANTS: dict[str, dict[str, str]] = {
    "sura_tarefas_app": {
        "tasks": "SELECT, INSERT, UPDATE",
        "task_history": "SELECT, INSERT",
    },
    "sura_tarefas_expurgo": {
        "tasks": "SELECT, DELETE",
        "task_history": "SELECT, DELETE",
    },
}


def upgrade() -> None:
    """Cria `tasks` e `task_history` do data-model.md e da as permissoes dos papeis."""

    op.create_table(
        "tasks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.String(length=4000), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("created_by", sa.String(length=64), nullable=False),
        sa.Column("assignee_id", sa.String(length=64), nullable=False),
        sa.Column("assignee_property_id", sa.String(length=64), nullable=True),
        sa.Column("assignee_sector_id", sa.String(length=64), nullable=True),
        sa.Column("created_by_property_id", sa.String(length=64), nullable=True),
        sa.Column("created_by_sector_id", sa.String(length=64), nullable=True),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("due_time", sa.Time(), nullable=True),
        sa.Column("source_type", sa.String(length=16), nullable=True),
        sa.Column("source_conversation_id", sa.String(length=64), nullable=True),
        sa.Column("source_message_id", sa.String(length=64), nullable=True),
        sa.Column("idempotency_key", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deletion_reason", sa.String(length=32), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_tasks"),
        # Repeticao com a mesma `Idempotency-Key` pelo mesmo criador (D8).
        sa.UniqueConstraint(
            "created_by", "idempotency_key", name="uq_tasks_created_by_idempotency"
        ),
        sa.CheckConstraint("status IN ('todo', 'inProgress', 'done')", name="ck_tasks_status"),
        sa.CheckConstraint(
            "(source_type IS NULL AND source_conversation_id IS NULL"
            " AND source_message_id IS NULL)"
            " OR (source_type IS NOT NULL AND source_type = 'chatMessage'"
            " AND source_conversation_id IS NOT NULL"
            " AND source_message_id IS NOT NULL)",
            name="ck_tasks_source",
        ),
        sa.CheckConstraint(
            "due_time IS NULL OR due_date IS NOT NULL", name="ck_tasks_due_time_with_date"
        ),
    )
    op.create_index(
        "ix_tasks_open_assignee",
        "tasks",
        ["assignee_id"],
        postgresql_where=sa.text("status <> 'done' AND deleted_at IS NULL"),
    )
    op.create_index("ix_tasks_created_by", "tasks", ["created_by"])
    op.create_index(
        "ix_tasks_retention", "tasks", [sa.text("coalesce(completed_at, deleted_at)")]
    )

    op.create_table(
        "task_history",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("task_id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(length=32), nullable=False),
        sa.Column("actor_type", sa.String(length=8), nullable=False),
        sa.Column("actor_id", sa.String(length=64), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "changes",
            sa.JSON().with_variant(postgresql.JSONB(), "postgresql"),
            nullable=False,
        ),
        sa.Column("reason", sa.String(length=32), nullable=True),
        sa.Column("correlation_id", sa.String(length=128), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_task_history"),
        # Sem cascata: o expurgo apaga o historico explicitamente (D14).
        sa.ForeignKeyConstraint(["task_id"], ["tasks.id"], name="fk_task_history_task_id"),
        sa.CheckConstraint(
            "actor_type <> 'user' OR actor_id IS NOT NULL", name="ck_task_history_user_actor"
        ),
    )

    if op.get_bind().dialect.name == "postgresql":
        _grant_table_privileges()


def downgrade() -> None:
    op.drop_table("task_history")
    op.drop_index("ix_tasks_retention", table_name="tasks")
    op.drop_index("ix_tasks_created_by", table_name="tasks")
    op.drop_index("ix_tasks_open_assignee", table_name="tasks")
    op.drop_table("tasks")


def _grant_table_privileges() -> None:
    """Da as permissoes so se o papel existir: bancos de teste nao tem os papeis (T010)."""

    for role, tables in TABLE_GRANTS.items():
        statements = " ".join(
            f"GRANT {privileges} ON TABLE {table} TO {role};"
            for table, privileges in tables.items()
        )
        op.execute(
            f"""
            DO $$
            BEGIN
                IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role}') THEN
                    {statements}
                END IF;
            END
            $$
            """
        )
