"""add property code

Revision ID: 20261018_org014a
Revises: 20261015_org011a
Create Date: 2026-10-18 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261018_org014a"
down_revision: str | None = "20261015_org011a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


PROPERTY_CODE_SEQUENCE = "properties_code_seq"
PROPERTY_CODE_CONSTRAINT = "uq_properties_code"


def _format_code(number: int) -> str:
    """Mesma regra de `format_property_code`, copiada aqui para a migration nao depender
    do codigo da aplicacao, que muda com o tempo."""

    return f"PRO-{number:04d}"


def upgrade() -> None:
    """Acrescenta o codigo interno da propriedade, unico e permanente (TASK-ORG-014,
    `RN-ORG-02`).

    As propriedades que ja existem recebem codigo aqui, na ordem do cadastro. No PostgreSQL
    os numeros saem da mesma sequence dos novos cadastros, que continua depois do ultimo
    numero atribuido. O SQLite dos testes nao tem sequence nem altera colunas: la, os
    numeros sao contados aqui e o batch recria a tabela.
    """

    connection = op.get_bind()
    is_postgres = connection.dialect.name == "postgresql"

    if is_postgres:
        op.execute(sa.schema.CreateSequence(sa.Sequence(PROPERTY_CODE_SEQUENCE)))

    op.add_column("properties", sa.Column("code", sa.String(16), nullable=True))

    rows = connection.execute(
        sa.text("SELECT id FROM properties ORDER BY created_at, id")
    ).all()
    for number, (property_id,) in enumerate(rows, start=1):
        if is_postgres:
            number = int(connection.scalar(sa.text(f"SELECT nextval('{PROPERTY_CODE_SEQUENCE}')")))
        connection.execute(
            sa.text("UPDATE properties SET code = :code WHERE id = :id"),
            {"code": _format_code(number), "id": property_id},
        )

    with op.batch_alter_table("properties") as batch:
        batch.alter_column("code", existing_type=sa.String(16), nullable=False)
        batch.create_unique_constraint(PROPERTY_CODE_CONSTRAINT, ["code"])


def downgrade() -> None:
    """Remove o codigo interno da propriedade e a sequence."""

    with op.batch_alter_table("properties") as batch:
        batch.drop_constraint(PROPERTY_CODE_CONSTRAINT, type_="unique")
        batch.drop_column("code")

    if op.get_bind().dialect.name == "postgresql":
        op.execute(sa.schema.DropSequence(sa.Sequence(PROPERTY_CODE_SEQUENCE)))
