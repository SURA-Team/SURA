from __future__ import annotations

from org_api.domain.audit import AuditAction, AuditCategory, AuditEvent
from org_api.infrastructure.repositories import InMemoryAuditRepository


def test_RecordGuardaEventosNaOrdemDeGravacao() -> None:
    repository = InMemoryAuditRepository()
    first = AuditEvent(
        event_id="audit-1",
        action=AuditAction.PROPERTY_CREATED,
        resource_type="property",
        resource_id="p-1",
        user_id="user-1",
        correlation_id="corr-1",
    )
    second = AuditEvent(
        event_id="audit-2",
        action=AuditAction.PROPERTY_INACTIVATED,
        resource_type="property",
        resource_id="p-1",
        user_id="user-1",
        correlation_id="corr-2",
    )

    repository.record(first)
    repository.record(second)

    assert repository.list_events() == [first, second]


def test_AuditEventUsaACategoriaAlteracoesDeCadastroPorPadrao() -> None:
    event = AuditEvent(
        event_id="audit-1",
        action=AuditAction.PROPERTY_UPDATED,
        resource_type="property",
        resource_id="p-1",
        user_id=None,
        correlation_id=None,
    )

    assert event.category is AuditCategory.REGISTRATION_CHANGES
    assert event.success is True
