"""Port de emissao dos eventos de auditoria."""

from __future__ import annotations

from typing import Protocol

from org_api.domain.audit import AuditEvent


class AuditTrail(Protocol):
    """Destino dos eventos da trilha de auditoria do ADR-008.

    A trilha nao e gravada no banco do servico: o ADR-008 rejeita a tabela de auditoria
    no PostgreSQL, e o ADR-029 confirma que ela vai para a saida do processo.
    """

    def record(self, event: AuditEvent) -> None: ...
