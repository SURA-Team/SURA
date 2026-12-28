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
    StructuredLogAuditTrail,
)
from org_api.settings import load_org_settings

revision: str = "20261202_org052a"
down_revision: str | None = "20261023_user017b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Valores copiados aqui, e nao lidos de `PropertyStatus`, porque `implementation` saiu do
# dominio. A auditoria, porem, usa o codigo da aplicacao (`AuditEvent`,
# `StructuredLogAuditTrail` e `load_org_settings`): se a assinatura deles mudar, esta
# migration precisa acompanhar para uma base nova continuar migrando.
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

    O evento vai para o log antes do commit da transacao do Alembic. Se uma migration
    seguinte, no mesmo `upgrade`, falhar e desfizer esta, o evento continua no log sem a
    mudanca correspondente no banco.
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

    audit_trail = StructuredLogAuditTrail(env=load_org_settings().sura_env)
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
