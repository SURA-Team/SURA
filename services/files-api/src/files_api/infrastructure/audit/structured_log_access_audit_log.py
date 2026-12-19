"""Auditoria do acesso as pastas como uma linha JSON por evento (ADR-008; ADR-054, item 10).

Segue o formato da trilha de auditoria em log estruturado do org-api. O motivo, a
validade e a pessoa concedida vao em `metadata`, so nesta trilha: o log tecnico das
rotas nunca os recebe.
"""

from __future__ import annotations

import json
import logging
from typing import Any
from uuid import uuid4

from sura_common.logging import build_log_record

from files_api.domain.access_audit import AccessAuditEvent
from files_api.infrastructure.json_logging import json_stdout_logger

ACCESS_AUDIT_LOGGER_NAME = "files_api.audit.access"
SERVICE_NAME = "files-api"
ACCESS_AUDIT_MESSAGE = "Evento de auditoria"


def build_access_audit_log_record(event: AccessAuditEvent, env: str) -> dict[str, Any]:
    """Monta o registro JSON do evento, com as chaves em camelCase (ADR-010)."""

    metadata: dict[str, Any] = {}
    if event.folder_id is not None:
        metadata["folderId"] = event.folder_id
    if event.file_id is not None:
        metadata["fileId"] = event.file_id
    metadata.update(event.details)

    return build_log_record(
        level="INFO",
        service=SERVICE_NAME,
        env=env,
        message=ACCESS_AUDIT_MESSAGE,
        eventType="audit",
        auditEventId=str(uuid4()),
        category=event.category.value,
        action=event.action.value,
        resourceType=event.resource_type,
        resourceId=event.resource_id,
        userId=event.user_id,
        result=event.result,
        correlationId=event.correlation_id,
        occurredAt=event.occurred_at.isoformat(),
        metadata=metadata or None,
    )


class StructuredLogAccessAuditLog:
    def __init__(self, env: str, logger: logging.Logger | None = None) -> None:
        self._env = env
        self._logger = logger or json_stdout_logger(ACCESS_AUDIT_LOGGER_NAME)

    def record(self, event: AccessAuditEvent) -> None:
        record = build_access_audit_log_record(event, self._env)
        self._logger.info(json.dumps(record, ensure_ascii=False, default=str))


class InMemoryAccessAuditLog:
    """Guarda os eventos em memoria, para os testes e o modo sem banco."""

    def __init__(self) -> None:
        self.events: list[AccessAuditEvent] = []

    def record(self, event: AccessAuditEvent) -> None:
        self.events.append(event)
