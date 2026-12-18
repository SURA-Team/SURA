"""Log tecnico da busca de tarefas: uma linha JSON por chamada (SPEC-039, D9).

Leva o alcance, os nomes dos filtros presentes, o numero de resultados, a latencia e a
correlacao. Nunca o texto buscado, o titulo de tarefa nem o nome da pessoa filtrada: o
texto buscado pode ser sensivel. Nao e evento de auditoria: ler o que a pessoa ja podia ler
nao entra no ADR-008.
"""

from __future__ import annotations

import json
import logging

from sura_common.logging import build_log_record

from tasks_api.application.ports.search_log import SearchLogEntry
from tasks_api.infrastructure.json_logging import json_stdout_logger

SEARCH_LOGGER_NAME = "tasks_api.search"
SERVICE_NAME = "tasks-api"
SEARCH_EVENT_TYPE = "tasks_search"


class StructuredSearchLog:
    def __init__(self, env: str, logger: logging.Logger | None = None) -> None:
        self._env = env
        self._logger = logger or json_stdout_logger(SEARCH_LOGGER_NAME)

    def record(self, entry: SearchLogEntry) -> None:
        record = build_log_record(
            level="INFO",
            service=SERVICE_NAME,
            env=self._env,
            message="Busca de tarefas",
            eventType=SEARCH_EVENT_TYPE,
            operation=entry.operation,
            scope=entry.scope,
            filters=list(entry.filters),
            results=entry.results,
            latencyMs=entry.latency_ms,
            correlationId=entry.correlation_id,
        )
        self._logger.info(json.dumps(record, ensure_ascii=False))
