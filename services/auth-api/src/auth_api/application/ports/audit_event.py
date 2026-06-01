"""Resumo: contrato de auditoria dos eventos de autenticacao."""

from __future__ import annotations

from datetime import datetime
from typing import Mapping, Protocol


class AuditEventPort(Protocol):
    """Porta para registrar eventos de auditoria sem acoplar infraestrutura."""

    def record_logout(
        self,
        *,
        user_id: str,
        session_id: str,
        occurred_at: datetime,
        metadata: Mapping[str, object] | None = None,
    ) -> None: ...
