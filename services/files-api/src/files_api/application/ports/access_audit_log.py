"""Port da auditoria do acesso as pastas (ADR-008; ADR-054, item 10).

No padrao do `security_event_log`: cada evento vira uma linha JSON da trilha de
auditoria. O motivo e o nome da pessoa vao so para a auditoria, nunca para o log
tecnico.
"""

from __future__ import annotations

from typing import Protocol

from files_api.domain.access_audit import AccessAuditEvent


class AccessAuditLog(Protocol):
    def record(self, event: AccessAuditEvent) -> None: ...
