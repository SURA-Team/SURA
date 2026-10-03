"""make sessions.activity_confirmation_required_at nullable

Revision ID: 20261003_15a
Revises: 20260930_16a
Create Date: 2026-10-03 00:00:00.000000

TASK-AUTH-015 (ADR-005): a confirmacao de atividade da sessao foi descontinuada.
O dominio deixa de preencher `activity_confirmation_required_at`, entao a coluna
precisa aceitar NULL para que o INSERT de uma sessao nova continue valido.

A coluna NAO e removida: nenhuma fonte exige o DROP, e manter as duas colunas
legadas (`activity_confirmation_required_at` e `confirmed_at`, esta ultima ja
nullable) mapeadas e inertes no ORM garante que um banco criado do zero e um
banco migrado fiquem com o mesmo schema. Nenhum dado e reescrito aqui: nem o
`expires_at` historico, nem `last_activity_at`, nem nada em `refresh_tokens`.
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20261003_15a"
down_revision: str | None = "20260930_16a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Permite NULL na coluna legada da confirmacao de atividade."""

    op.alter_column(
        "sessions",
        "activity_confirmation_required_at",
        existing_type=sa.DateTime(timezone=True),
        nullable=True,
        existing_nullable=False,
    )


def downgrade() -> None:
    """Volta a coluna legada para NOT NULL.

    Limitacao de reversibilidade, registrada explicitamente: as linhas criadas
    enquanto esta revisao estava aplicada tem NULL porque o valor nunca existiu —
    a confirmacao de atividade ja estava descontinuada. O preenchimento abaixo
    NAO reconstroi historico: ele apenas sintetiza, a partir de `started_at`, o
    valor que a politica antiga (janela de 2700 s) teria derivado, para que o
    schema volte a ser compativel com a versao anterior do codigo.

    As linhas que ja possuiam valor antes do upgrade nao sao sobrescritas, porque
    o UPDATE alcanca somente as colunas nulas.
    """

    op.execute(
        "UPDATE sessions "
        "SET activity_confirmation_required_at = started_at + INTERVAL '2700 seconds' "
        "WHERE activity_confirmation_required_at IS NULL"
    )
    op.alter_column(
        "sessions",
        "activity_confirmation_required_at",
        existing_type=sa.DateTime(timezone=True),
        nullable=False,
        existing_nullable=True,
    )
