"""Evento `PropertySectorManagersEnded` dos encerramentos automaticos da lista de
responsaveis do setor na propriedade (SPEC-009, research D7 e D10).

Usado pela inativacao da propriedade (`propertyInactivated`), pela retirada do setor do
tipo (`sectorRemovedFromType`) e pelo efeito da transferencia e da inativacao do usuario
(`userTransferred` e `userInactivated`, com o `operationId`).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from datetime import datetime

from org_api.application.ports.audit_trail import AuditTrail
from org_api.application.ports.property_sector_manager_repository import (
    EndedSectorManagers,
)
from org_api.domain.audit import AuditAction, AuditEvent
from org_api.domain.property_sector_managers import (
    PROPERTY_SECTOR_RESOURCE_TYPE,
    property_sector_resource_id,
    replacement_summary,
    sector_managers_audit_metadata,
)


def record_ended_sector_managers(
    audit_trail: AuditTrail,
    ended: Iterable[EndedSectorManagers],
    reason: str,
    user_id: str | None,
    correlation_id: str | None,
    event_id_factory: Callable[[], str],
    clock: Callable[[], datetime],
    operation_id: str | None = None,
) -> None:
    """Um evento por lista alterada, so com identificadores, depois da gravacao.

    `user_id` e quem fez a operacao de origem, ou o `requestedBy` da SPEC-013.
    """

    for item in ended:
        audit_trail.record(
            AuditEvent(
                event_id=event_id_factory(),
                action=AuditAction.PROPERTY_SECTOR_MANAGERS_ENDED,
                resource_type=PROPERTY_SECTOR_RESOURCE_TYPE,
                resource_id=property_sector_resource_id(item.property_id, item.sector_id),
                user_id=user_id,
                correlation_id=correlation_id,
                metadata=sector_managers_audit_metadata(
                    item.property_id,
                    item.sector_id,
                    replacement_summary(item.previous, item.remaining),
                    item.version,
                    reason,
                    operation_id,
                ),
                created_at=clock(),
            )
        )
