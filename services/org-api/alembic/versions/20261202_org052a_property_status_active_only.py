"""property status active only

Revision ID: 20261202_org052a
Revises: 20261023_user017b
Create Date: 2026-12-02 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

import sqlalchemy as sa
from alembic import op

from org_api.domain.audit import AuditAction, AuditEvent
from org_api.infrastructure.audit.structured_log_audit_trail import (
    AUDIT_LOGGER_NAME,
    StructuredLogAuditTrail,
)
from org_api.infrastructure.json_logging import json_stdout_logger
from org_api.settings import load_org_settings

revision: str = "20261202_org052a"
down_revision: str | None = "20261023_user017b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Valores copiados aqui, e nao lidos de `PropertyStatus`, porque `implementation` saiu do
# dominio e a migration nao pode depender do codigo da aplicacao, que muda com o tempo.
IMPLEMENTATION = "implementation"
ACTIVE = "active"
PROPERTY_RESOURCE_TYPE = "property"


def upgrade() -> None:
    """Passa a Ativa as propriedades gravadas como "Em implantacao" (ADR-037, item 5;
    SPEC-005, D2).

    Cada propriedade migrada sobe de versao, para invalidar o `ETag` que algum cliente
    tenha guardado (ADR-017), e ganha um evento de auditoria `PropertyUpdated` sem usuario,
    com a origem na `metadata` (ADR-008). Rodar de novo nao encontra linhas e nao grava
    nada.
    """

    migrated = (
        op.get_bind()
        .execute(
            sa.text(
                "UPDATE properties SET status = :active, version = version + 1,"
                " updated_at = CURRENT_TIMESTAMP WHERE status = :implementation RETURNING id"
            ),
            {"active": ACTIVE, "implementation": IMPLEMENTATION},
        )
        .scalars()
        .all()
    )

    if not migrated:
        return

    # O `fileConfig` do `env.py` desliga os loggers que ja existiam; sem isto, o evento de
    # auditoria se perderia quando a migration roda no mesmo processo que os criou.
    logger = json_stdout_logger(AUDIT_LOGGER_NAME)
    logger.disabled = False
    audit_trail = StructuredLogAuditTrail(env=load_org_settings().sura_env, logger=logger)
    now = datetime.now(UTC)
    for property_id in sorted(migrated):
        audit_trail.record(
            AuditEvent(
                event_id=str(uuid4()),
                action=AuditAction.PROPERTY_UPDATED,
                resource_type=PROPERTY_RESOURCE_TYPE,
                resource_id=property_id,
                user_id=None,
                correlation_id=None,
                metadata={
                    "origin": "ADR-037",
                    "changes": {"status": {"from": IMPLEMENTATION, "to": ACTIVE}},
                },
                created_at=now,
            )
        )


def downgrade() -> None:
    """Nao reverte: depois da migracao, nao ha como saber quais propriedades eram
    "Em implantacao" (ADR-037, consequencias)."""
