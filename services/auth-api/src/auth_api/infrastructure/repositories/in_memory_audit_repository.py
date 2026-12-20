"""Repositorio in-memory de eventos de auditoria."""

from __future__ import annotations

from copy import deepcopy
from threading import RLock

from auth_api.domain.audit import AuditEvent


class InMemoryAuditRepository:
    """Armazena eventos em memoria para desenvolvimento e testes."""

    def __init__(self) -> None:
        self._events: list[AuditEvent] = []
        self._lock = RLock()

    def record(self, event: AuditEvent) -> None:
        """Registra um evento de auditoria."""

        with self._lock:
            self._events.append(deepcopy(event))

    def list_events(self) -> list[AuditEvent]:
        """Retorna copia dos eventos registrados."""

        with self._lock:
            return deepcopy(self._events)

