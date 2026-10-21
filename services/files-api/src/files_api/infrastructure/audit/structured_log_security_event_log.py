"""Eventos de seguranca como uma linha JSON por evento na saida padrao (ADR-008).

Segue o formato da trilha de auditoria em log estruturado do org-api, na categoria
`security` do ADR-008. O registro traz o fato, o usuario e o motivo (ADR-023) e nunca o
arquivo: nem conteudo, nem nome, nem chave do objeto.
"""

from __future__ import annotations

import json
import logging
from typing import Any
from uuid import uuid4

from sura_common.logging import build_log_record

from files_api.domain.security_event import FileSecurityEvent
from files_api.infrastructure.json_logging import json_stdout_logger

SECURITY_LOGGER_NAME = "files_api.audit"
SERVICE_NAME = "files-api"
SECURITY_MESSAGE = "Evento de seguranca"
SECURITY_CATEGORY = "security"


def build_security_event_log_record(event: FileSecurityEvent, env: str) -> dict[str, Any]:
    """Monta o registro JSON do evento, com as chaves em camelCase (ADR-010)."""

    return build_log_record(
        level="WARNING",
        service=SERVICE_NAME,
        env=env,
        message=SECURITY_MESSAGE,
        eventType="audit",
        auditEventId=str(uuid4()),
        category=SECURITY_CATEGORY,
        action=event.action,
        resourceType="file",
        resourceId=event.file_id,
        userId=event.user_id,
        result="failure",
        occurredAt=event.occurred_at.isoformat(),
        metadata={"reason": event.reason.value},
    )


class StructuredLogSecurityEventLog:
    def __init__(self, env: str, logger: logging.Logger | None = None) -> None:
        self._env = env
        self._logger = logger or json_stdout_logger(SECURITY_LOGGER_NAME)

    def record(self, event: FileSecurityEvent) -> None:
        record = build_security_event_log_record(event, self._env)
        self._logger.warning(json.dumps(record, ensure_ascii=False, default=str))
