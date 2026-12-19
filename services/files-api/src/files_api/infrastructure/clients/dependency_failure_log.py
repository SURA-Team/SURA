"""Log tecnico das falhas nas chamadas a outros servicos.

A resposta HTTP nao expoe o motivo da falha; ele fica neste log, em JSON, com o
identificador de correlacao para cruzar com a dependencia. Nunca recebe token.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from sura_common.logging import build_log_record

from files_api.infrastructure.json_logging import json_stdout_logger

DEPENDENCY_LOGGER_NAME = "files_api.dependencies"
SERVICE_NAME = "files-api"
FAILURE_MESSAGE = "Falha na chamada a dependencia"

CIRCUIT_OPEN = "circuit_open"
NETWORK_ERROR = "network_error"
HTTP_STATUS = "http_status"
INVALID_RESPONSE = "invalid_response"
MISSING_SUBJECT = "missing_subject"
SERVICE_TOKEN_UNAVAILABLE = "service_token_unavailable"

DEPENDENCY_FAILURE = "dependency_failure"


def build_dependency_failure_record(
    *,
    env: str,
    dependency: str,
    reason: str,
    correlation_id: str | None,
    status_code: int | None = None,
    error_type: str | None = None,
    event_type: str = DEPENDENCY_FAILURE,
) -> dict[str, Any]:
    """Monta o registro JSON da falha, com as chaves em camelCase (ADR-010)."""

    return build_log_record(
        level="WARNING",
        service=SERVICE_NAME,
        env=env,
        message=FAILURE_MESSAGE,
        eventType=event_type,
        dependency=dependency,
        reason=reason,
        statusCode=status_code,
        errorType=error_type,
        correlationId=correlation_id,
    )


class DependencyFailureLog:
    """Registra as falhas de uma dependencia, como `auth-api` ou `users-api`."""

    def __init__(
        self,
        dependency: str,
        env: str = "local",
        logger: logging.Logger | None = None,
        event_type: str = DEPENDENCY_FAILURE,
    ) -> None:
        self._dependency = dependency
        self._env = env
        self._event_type = event_type
        self._logger = logger or json_stdout_logger(DEPENDENCY_LOGGER_NAME)

    def record(
        self,
        reason: str,
        correlation_id: str | None,
        status_code: int | None = None,
        error_type: str | None = None,
    ) -> None:
        record = build_dependency_failure_record(
            env=self._env,
            dependency=self._dependency,
            reason=reason,
            correlation_id=correlation_id,
            status_code=status_code,
            error_type=error_type,
            event_type=self._event_type,
        )
        self._logger.warning(json.dumps(record, ensure_ascii=False))
