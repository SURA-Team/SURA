"""Porta de emissao dos eventos de auditoria."""

from __future__ import annotations

from typing import Protocol

from tasks_api.domain.audit import AuditEvent


class AuditTrail(Protocol):
    """Destino dos eventos da trilha de auditoria do ADR-008, fora do banco do servico."""

    def record(self, event: AuditEvent) -> None: ...
