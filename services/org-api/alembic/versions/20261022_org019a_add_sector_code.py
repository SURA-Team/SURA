"""add sector code

Revision ID: 20261022_org019a
Revises: 20261020_org010a
Create Date: 2026-10-22 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261022_org019a"
down_revision: str | None = "20261020_org010a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


SECTOR_CODE_SEQUENCE = "sectors_code_seq"
SECTOR_CODE_CONSTRAINT = "uq_sectors_code"


def _format_code(number: int) -> str:
    """Mesma regra de `format_sector_code`, copiada aqui para a migration nao depender
    do codigo da aplicacao, que muda com o tempo."""

    return f"SET-{number:04d}"


def upgrade() -> None:
    """Acrescenta o codigo interno do setor, unico e permanente (TASK-ORG-019,
    `RN-ORG-66`).

    Os setores que ja existem recebem codigo aqui, na ordem do cadastro, como a
    TASK-ORG-014 fez com as propriedades. No PostgreSQL os numeros saem da mesma sequence
    dos novos cadastros, que continua depois do ultimo numero atribuido. O SQLite dos
    testes nao tem sequence nem altera colunas: la, os numeros sao contados aqui e o
    batch recria a tabela.
    """

    connection = op.get_bind()
    is_postgres = connection.dialect.name == "postgresql"

    if is_postgres:
        op.execute(sa.schema.CreateSequence(sa.Sequence(SECTOR_CODE_SEQUENCE)))

    op.add_column("sectors", sa.Column("code", sa.String(16), nullable=True))

    rows = connection.execute(sa.text("SELECT id FROM sectors ORDER BY created_at, id")).all()
    for number, (sector_id,) in enumerate(rows, start=1):
        if is_postgres:
            number = int(connection.scalar(sa.text(f"SELECT nextval('{SECTOR_CODE_SEQUENCE}')")))
        connection.execute(
            sa.text("UPDATE sectors SET code = :code WHERE id = :id"),
            {"code": _format_code(number), "id": sector_id},
        )

    with op.batch_alter_table("sectors") as batch:
        batch.alter_column("code", existing_type=sa.String(16), nullable=False)
        batch.create_unique_constraint(SECTOR_CODE_CONSTRAINT, ["code"])


def downgrade() -> None:
    """Remove o codigo interno do setor e a sequence."""

    with op.batch_alter_table("sectors") as batch:
        batch.drop_constraint(SECTOR_CODE_CONSTRAINT, type_="unique")
        batch.drop_column("code")

    if op.get_bind().dialect.name == "postgresql":
        op.execute(sa.schema.DropSequence(sa.Sequence(SECTOR_CODE_SEQUENCE)))
