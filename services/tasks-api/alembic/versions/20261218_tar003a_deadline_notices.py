"""ancora e etapa dos avisos de prazo e pedido de envio dos avisos (SPEC-037)

Revision ID: 20261218_tar003a
Revises: 20261208_tar002a
Create Date: 2026-12-18 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261218_tar003a"
down_revision: str | None = "20261208_tar002a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Tarefas que ainda podem ter aviso de prazo (D4): abertas, com responsavel e prazo, e
# sem a ultima etapa tratada.
DEADLINE_CANDIDATES = (
    "status <> 'done' AND deleted_at IS NULL AND assignee_id IS NOT NULL"
    " AND due_date IS NOT NULL AND deadline_notice_stage < 3"
)
# O servico grava, reserva, reagenda e apaga os pedidos de envio (D3).
OUTBOX_GRANTS = {"sura_tarefas_app": "SELECT, INSERT, UPDATE, DELETE"}


def upgrade() -> None:
    """Aplica o data-model.md da SPEC-037.

    As tarefas ja gravadas recebem como ancora o instante da migracao: nenhuma delas ganha
    aviso de um horario que ja passou (D5).
    """

    # O SQLite do teste de migracoes recria a tabela no `batch` e perde o indice por
    # expressao: ele sai antes e volta depois, como na `tar002a`.
    op.drop_index("ix_tasks_retention", table_name="tasks")
    with op.batch_alter_table("tasks") as batch:
        batch.add_column(
            sa.Column("notice_anchor_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch.add_column(
            sa.Column(
                "deadline_notice_stage",
                sa.SmallInteger(),
                nullable=False,
                server_default=sa.text("0"),
            )
        )
    op.execute("UPDATE tasks SET notice_anchor_at = CURRENT_TIMESTAMP")
    with op.batch_alter_table("tasks") as batch:
        # Sem ancora informada, a tarefa e armada no instante em que e gravada.
        batch.alter_column(
            "notice_anchor_at",
            existing_type=sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        )
        batch.create_check_constraint(
            "ck_tasks_deadline_notice_stage", "deadline_notice_stage BETWEEN 0 AND 3"
        )
    op.create_index(
        "ix_tasks_retention", "tasks", [sa.text("coalesce(deleted_at, completed_at)")]
    )
    op.create_index(
        "ix_tasks_deadline_notice",
        "tasks",
        ["due_date"],
        postgresql_where=sa.text(DEADLINE_CANDIDATES),
    )

    op.create_table(
        "notification_outbox",
        sa.Column("event_key", sa.String(length=128), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column(
            "event",
            sa.JSON().with_variant(postgresql.JSONB(), "postgresql"),
            nullable=False,
        ),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_error", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("event_key", name="pk_notification_outbox"),
    )
    op.create_index(
        "ix_notification_outbox_next_attempt", "notification_outbox", ["next_attempt_at"]
    )
    _grant_outbox_privileges()


def downgrade() -> None:
    op.drop_index("ix_notification_outbox_next_attempt", table_name="notification_outbox")
    op.drop_table("notification_outbox")
    op.drop_index("ix_tasks_deadline_notice", table_name="tasks")
    op.drop_index("ix_tasks_retention", table_name="tasks")
    with op.batch_alter_table("tasks") as batch:
        batch.drop_constraint("ck_tasks_deadline_notice_stage", type_="check")
        batch.drop_column("deadline_notice_stage")
        batch.drop_column("notice_anchor_at")
    op.create_index(
        "ix_tasks_retention", "tasks", [sa.text("coalesce(deleted_at, completed_at)")]
    )


def _grant_outbox_privileges() -> None:
    """So no PostgreSQL e so se o papel existir: bancos de teste nao tem os papeis."""

    if op.get_bind().dialect.name != "postgresql":
        return
    for role, privileges in OUTBOX_GRANTS.items():
        op.execute(
            f"""
            DO $$
            BEGIN
                IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role}') THEN
                    GRANT {privileges} ON TABLE notification_outbox TO {role};
                END IF;
            END
            $$
            """
        )
