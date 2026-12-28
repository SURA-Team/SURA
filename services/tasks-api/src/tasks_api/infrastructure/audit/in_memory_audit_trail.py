"""Trilha de auditoria em memoria, para testes."""

from __future__ import annotations

from tasks_api.domain.audit import AuditEvent


class InMemoryAuditTrail:
    """Guarda os eventos em lista, na ordem de emissao."""

    def __init__(self) -> None:
        self._events: list[AuditEvent] = []

    def record(self, event: AuditEvent) -> None:
        self._events.append(event)

    def list_events(self) -> list[AuditEvent]:
        return list(self._events)
