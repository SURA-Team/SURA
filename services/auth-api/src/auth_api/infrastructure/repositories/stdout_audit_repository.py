"""Repositorio de auditoria em log estruturado na saida padrao (TASK-AUTH-034, ADR-008)."""

from __future__ import annotations

import atexit
import json
import logging
import sys
from logging.handlers import QueueHandler, QueueListener
from queue import SimpleQueue
from typing import Any, TextIO

from sura_common.logging import build_log_record

from auth_api.domain.audit import (
    SENSITIVE_AUDIT_METADATA_KEYS,
    AuditEvent,
    AuditEventType,
    audit_category,
)

# Marca o registro como auditoria, para a infraestrutura distingui-lo do log tecnico.
AUDIT_LOG_EVENT_TYPE = "audit"
AUDIT_LOG_MESSAGE = "Evento de auditoria"
AUDIT_LOG_SERVICE = "auth-api"


class StdoutAuditRepository:
    """Escreve cada evento como uma linha JSON na saida padrao.

    A escrita acontece em uma thread propria (QueueListener), para que a
    gravacao nao bloqueie a resposta da operacao auditada. A infraestrutura
    leva a saida ao CloudWatch Logs; no ambiente local, ela aparece em
    `docker logs` (ADR-022).
    """

    def __init__(self, *, env: str, stream: TextIO | None = None) -> None:
        self._env = env
        self._queue: SimpleQueue[logging.LogRecord] = SimpleQueue()

        self._output = logging.StreamHandler(stream if stream is not None else sys.stdout)
        self._output.setFormatter(logging.Formatter("%(message)s"))
        self._queue_handler = QueueHandler(self._queue)

        self._logger = logging.getLogger(f"{__name__}.{id(self)}")
        self._logger.setLevel(logging.INFO)
        self._logger.propagate = False
        self._logger.addHandler(self._queue_handler)

        self._listener = QueueListener(self._queue, self._output)
        self._listener.start()
        self._closed = False
        atexit.register(self.close)

    def record(self, event: AuditEvent) -> None:
        """Enfileira o evento; a serializacao acontece aqui, a escrita na thread."""

        line = json.dumps(self._build_record(event), ensure_ascii=False, default=str)
        self._logger.info(line)

    def close(self) -> None:
        """Escreve os eventos pendentes e encerra a thread de escrita.

        Depois do fechamento, um evento ainda recebido e escrito direto na
        saida, para nao ser descartado em silencio.
        """

        if self._closed:
            return

        self._closed = True
        self._logger.removeHandler(self._queue_handler)
        self._listener.stop()
        self._logger.addHandler(self._output)
        atexit.unregister(self.close)

    def _build_record(self, event: AuditEvent) -> dict[str, Any]:
        return build_log_record(
            level="INFO",
            service=AUDIT_LOG_SERVICE,
            env=self._env,
            message=AUDIT_LOG_MESSAGE,
            eventType=AUDIT_LOG_EVENT_TYPE,
            # camelCase, como os tipos de evento desde a TASK-AUTH-023 (ADR-010).
            audit={
                "eventId": event.event_id,
                "eventType": _event_type_value(event.event_type),
                "category": audit_category(AuditEventType(_event_type_value(event.event_type))).value,
                "createdAt": event.created_at.isoformat(),
                "userId": event.user_id,
                "sessionId": event.session_id,
                "refreshTokenId": event.refresh_token_id,
                "reason": event.reason,
                "success": event.success,
                "resourceType": _enum_value(event.resource_type),
                "resourceId": event.resource_id,
                "correlationId": event.correlation_id,
                "ipAddress": event.ip_address,
                "metadata": _filter_sensitive_metadata(event.metadata),
            },
        )


def _event_type_value(event_type: object) -> str:
    """So tipos do catalogo atual: um tipo removido (TASK-AUTH-015) levanta ValueError,
    como fazia o repositorio PostgreSQL."""

    return AuditEventType(getattr(event_type, "value", event_type)).value


def _enum_value(value: object) -> object:
    return getattr(value, "value", value)


def _filter_sensitive_metadata(metadata: dict[str, Any]) -> dict[str, Any]:
    return {
        key: _filter_sensitive_value(value)
        for key, value in metadata.items()
        if key.lower() not in SENSITIVE_AUDIT_METADATA_KEYS
    }


def _filter_sensitive_value(value: Any) -> Any:
    if isinstance(value, dict):
        return _filter_sensitive_metadata(value)

    if isinstance(value, list | tuple):
        return [_filter_sensitive_value(item) for item in value]

    return value
