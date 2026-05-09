"""Servico de auditoria baseado em logging estruturado."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Mapping

from auth_api.application.ports.audit_event import AuditEventPort

logger = logging.getLogger(__name__)


class LoggingAuditService(AuditEventPort):
    """Registra eventos de auditoria de autenticacao via logger."""

    def record_logout(
        self,
        *,
        user_id: str,
        session_id: str,
        occurred_at: datetime,
        metadata: Mapping[str, object] | None = None,
    ) -> None:
        """Registra um evento de logout sem expor refresh token bruto."""

        logger.info(
            "auth.logout",
            extra={
                "event_type": "AUTH_LOGOUT",
                "user_id": user_id,
                "session_id": session_id,
                "occurred_at": occurred_at.isoformat(),
                "metadata": dict(metadata or {}),
            },
        )
