"""silêncio das conversas por período de participação (conversation_mutes)

Revision ID: chat_s028_silencio
Revises: 20261217_chat033
Create Date: 2026-12-18 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# SPEC-028, T003 (modelo de dados; pesquisa R1, decisão D1). Parte da ponta da `dev`
# (`20261217_chat033`); se outra migração entrar antes, o `down_revision` é refeito.
revision: str = "chat_s028_silencio"
down_revision: str | None = "20261217_chat033"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria `conversation_mutes`: um silêncio por período de participação.

    Só acréscimo. A linha vencida não é apagada: as consultas só consideram
    `duration = 'always' OR muted_until > now()`, e o próximo silêncio a substitui. O
    período apagado leva o silêncio junto (`ON DELETE CASCADE`).
    """

    op.create_table(
        "conversation_mutes",
        sa.Column("participant_id", sa.Uuid(), nullable=False),
        sa.Column("duration", sa.String(length=16), nullable=False),
        sa.Column("muted_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("muted_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("participant_id", name="pk_conversation_mutes"),
        sa.ForeignKeyConstraint(
            ["participant_id"],
            ["conversation_participants.id"],
            name="fk_conversation_mutes_participant",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "duration IN ('eightHours', 'oneWeek', 'always')",
            name="ck_conversation_mutes_duration",
        ),
        # `muted_until` nulo só em `always` (MuteDuration do contrato).
        sa.CheckConstraint(
            "(duration = 'always') = (muted_until IS NULL)",
            name="ck_conversation_mutes_until",
        ),
        sa.CheckConstraint(
            "muted_until IS NULL OR muted_until > muted_at",
            name="ck_conversation_mutes_order",
        ),
    )


def downgrade() -> None:
    op.drop_table("conversation_mutes")
