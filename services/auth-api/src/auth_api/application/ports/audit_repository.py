"""Port de persistencia de eventos de auditoria."""

from __future__ import annotations

from typing import Protocol

from auth_api.domain.audit import AuditEvent


class AuditRepository(Protocol):
    """Contrato minimo para gravacao de eventos de auditoria."""

    def record(self, event: AuditEvent) -> None: ...

