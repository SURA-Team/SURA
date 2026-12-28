"""Log de erro do cancelamento de convites sem a mudanca da estrutura (SPEC-010, D13 e D22).

Quem opera procura os convites pela `operationKey` no Servico de Usuarios e decide repetir a
operacao ou reenviar os convites. O registro nao leva token nem dado pessoal.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from sura_common.logging import build_log_record

from org_api.application.ports.invitation_canceller import CancellationFailure
from org_api.infrastructure.json_logging import json_stdout_logger

CANCELLATION_LOGGER_NAME = "org_api.invitation_cancellation"
SERVICE_NAME = "org-api"
WITHOUT_STRUCTURE_CHANGE = "invitation_cancellation_without_structure_change"
REFUSED = "invitation_cancellation_refused"
MESSAGES = {
    WITHOUT_STRUCTURE_CHANGE: "Convites podem ter sido cancelados sem a estrutura mudar",
    REFUSED: "O Servico de Usuarios recusou o cancelamento de convites",
}


def build_cancellation_failure_record(*, env: str, failure: CancellationFailure) -> dict[str, Any]:
    """Monta o registro JSON, com as chaves em camelCase (ADR-010)."""

    event_type = REFUSED if failure.outcome is None else WITHOUT_STRUCTURE_CHANGE

    return build_log_record(
        level="ERROR",
        service=SERVICE_NAME,
        env=env,
        message=MESSAGES[event_type],
        eventType=event_type,
        operation=failure.operation,
        resourceType=failure.resource_type,
        resourceId=failure.resource_id,
        operationKey=failure.operation_key,
        cancellationOutcome=failure.outcome.value if failure.outcome else None,
        cancelledInvitationsCount=failure.cancelled_invitations_count,
        statusCode=failure.status_code,
        errorCode=failure.error_code,
        errorType=failure.error_type,
        correlationId=failure.correlation_id,
    )


class StructuredCancellationFailureLog:
    """Implementa o port CancellationFailureLog na saida padrao, uma linha JSON por falha."""

    def __init__(self, env: str = "local", logger: logging.Logger | None = None) -> None:
        self._env = env
        self._logger = logger or json_stdout_logger(CANCELLATION_LOGGER_NAME)

    def record(self, failure: CancellationFailure) -> None:
        record = build_cancellation_failure_record(env=self._env, failure=failure)
        self._logger.error(json.dumps(record, ensure_ascii=False))
