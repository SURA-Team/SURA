"""Trilhas de auditoria do users-api (ADR-008).

Cada evento sai como uma linha JSON na saida padrao. Nunca recebe token, senha ou outro
segredo.
"""

from __future__ import annotations

import json
import logging
import sys
from typing import Any

from sura_common.logging import build_log_record

from users_api.domain.audit import AuditEvent

AUDIT_LOGGER_NAME = "users_api.audit"
SERVICE_NAME = "users-api"


def build_audit_log_record(event: AuditEvent, env: str) -> dict[str, Any]:
    """Monta o registro JSON do evento, com as chaves em camelCase (ADR-010)."""

    return build_log_record(
        level="INFO",
        service=SERVICE_NAME,
        env=env,
        message="Evento de auditoria",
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
    def __init__(self, env: str, logger: logging.Logger | None = None) -> None:
        self._env = env
        self._logger = logger or _json_stdout_logger(AUDIT_LOGGER_NAME)

    def record(self, event: AuditEvent) -> None:
        record = build_audit_log_record(event, self._env)
        self._logger.info(json.dumps(record, ensure_ascii=False, default=str))


class InMemoryAuditTrail:
    """Guarda os eventos em lista, para testes."""

    def __init__(self) -> None:
        self.events: list[AuditEvent] = []

    def record(self, event: AuditEvent) -> None:
        self.events.append(event)


def _json_stdout_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False

    return logger
