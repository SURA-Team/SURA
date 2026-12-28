"""Revogacao das sessoes do usuario pela Auth API (`revokeUserSessions`, TASK-AUTH-031).

A operacao e idempotente pela `Idempotency-Key`: queda de conexao, timeout e HTTP 5xx sao
repetidos com a mesma chave ate `max_retries`. Sem a confirmacao (HTTP 200), o resultado e
desconhecido e a inativacao nao e concluida (ADR-025). A autenticacao entre servicos esta
PENDENTE e depende de ADR proprio.
"""

from __future__ import annotations

import json
from urllib.parse import quote

import httpx
from sura_common.logging import build_log_record
from sura_common.tracing import CORRELATION_ID_HEADER

from users_api.application.errors import SessionRevocationUnavailableError
from users_api.infrastructure.clients.auth_api_permission_resolver import (
    DEPENDENCY_LOGGER_NAME,
    _json_stdout_logger,
)

REVOKE_PATH = "auth/users/{user_id}/sessions/revoke"
IDEMPOTENCY_KEY_HEADER = "Idempotency-Key"

# Mesmo logger JSON das demais falhas da Auth API, para as pendentes aparecerem juntas.
logger = _json_stdout_logger(DEPENDENCY_LOGGER_NAME)


class AuthApiSessionRevoker:
    def __init__(self, client: httpx.Client, max_retries: int = 1, env: str = "local") -> None:
        self._client = client
        self._max_retries = max_retries
        self._env = env

    def revoke_all(self, user_id: str, idempotency_key: str, correlation_id: str | None) -> None:
        headers = {IDEMPOTENCY_KEY_HEADER: idempotency_key}
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id
        path = REVOKE_PATH.format(user_id=quote(user_id, safe=""))

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.post(path, headers=headers)
            except httpx.HTTPError as exc:
                reason = type(exc).__name__
            else:
                if response.status_code == httpx.codes.OK:
                    return
                reason = f"http_{response.status_code}"
                if response.status_code < 500:
                    self._log_failure(reason, attempt, correlation_id)
                    break

            self._log_failure(reason, attempt, correlation_id)

        raise SessionRevocationUnavailableError

    def _log_failure(self, reason: str, attempt: int, correlation_id: str | None) -> None:
        """Log JSON em camelCase (ADR-010), sem token nem identificador do usuario."""

        record = build_log_record(
            level="WARNING",
            service="users-api",
            env=self._env,
            message="Falha na revogacao das sessoes",
            eventType="dependency_failure",
            dependency="auth-api",
            reason=reason,
            attempt=attempt + 1,
            correlationId=correlation_id,
        )
        logger.warning(json.dumps(record, ensure_ascii=False))
