"""create job titles table

Revision ID: 20261014_org004a
Revises: 20261005_org008a
Create Date: 2026-10-14 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261014_org004a"
down_revision: str | None = "20261005_org008a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


JOB_TITLE_CODE_SEQUENCE = "job_titles_code_seq"


def upgrade() -> None:
    """Cria a tabela do catalogo de cargos, com codigo e nome normalizado unicos (TASK-ORG-004)."""

    # No PostgreSQL o codigo vem de uma sequence, que nunca devolve um numero ja usado.
    if op.get_bind().dialect.name == "postgresql":
        op.execute(sa.schema.CreateSequence(sa.Sequence(JOB_TITLE_CODE_SEQUENCE)))

    op.create_table(
        "job_titles",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("code", sa.String(length=16), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("name_key", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
        sa.UniqueConstraint("name_key"),
    )
    op.create_index(op.f("ix_job_titles_status"), "job_titles", ["status"], unique=False)


def downgrade() -> None:
    """Remove a tabela do catalogo de cargos e a sequence do codigo."""

    op.drop_index(op.f("ix_job_titles_status"), table_name="job_titles")
    op.drop_table("job_titles")

    if op.get_bind().dialect.name == "postgresql":
        op.execute(sa.schema.DropSequence(sa.Sequence(JOB_TITLE_CODE_SEQUENCE)))
