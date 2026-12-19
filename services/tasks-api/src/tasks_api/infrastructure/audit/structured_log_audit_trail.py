"""Trilha de auditoria como uma linha JSON por evento na saida padrao (ADR-008 e ADR-029).

Nunca recebe token, senha ou outro segredo.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from sura_common.logging import build_log_record

from tasks_api.domain.audit import AuditEvent
from tasks_api.infrastructure.json_logging import json_stdout_logger

AUDIT_LOGGER_NAME = "tasks_api.audit"
SERVICE_NAME = "tasks-api"
AUDIT_MESSAGE = "Evento de auditoria"


def build_audit_log_record(event: AuditEvent, env: str) -> dict[str, Any]:
    """Monta o registro JSON do evento, com as chaves em camelCase (ADR-010)."""

    return build_log_record(
        level="INFO",
        service=SERVICE_NAME,
        env=env,
        message=AUDIT_MESSAGE,
        eventType="audit",
        auditEventId=event.event_id,
        category=event.category.value,
        action=event.action.value,
        resourceType=event.resource_type,
        resourceId=event.resource_id,
        userId=event.user_id,
        result="success" if event.success else "failure",
        correlationId=event.correlation_id,
        occurredAt=event.created_at.isoformat(),
        metadata=event.metadata or None,
    )


class StructuredLogAuditTrail:
    """Escreve cada evento de auditoria como uma linha JSON na saida padrao."""

    def __init__(self, env: str, logger: logging.Logger | None = None) -> None:
        self._env = env
        self._logger = logger or json_stdout_logger(AUDIT_LOGGER_NAME)

    def record(self, event: AuditEvent) -> None:
        record = build_audit_log_record(event, self._env)
        self._logger.info(json.dumps(record, ensure_ascii=False, default=str))
