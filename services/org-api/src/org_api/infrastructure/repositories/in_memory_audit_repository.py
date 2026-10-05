"""Repositorio em memoria de eventos de auditoria."""

from __future__ import annotations

from org_api.domain.audit import AuditEvent


class InMemoryAuditRepository:
    """Guarda os eventos em lista, na ordem de gravacao."""

    def __init__(self) -> None:
        self._events: list[AuditEvent] = []

    def record(self, event: AuditEvent) -> None:
        self._events.append(event)

    def list_events(self) -> list[AuditEvent]:
        return list(self._events)
