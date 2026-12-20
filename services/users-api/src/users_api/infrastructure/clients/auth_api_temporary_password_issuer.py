"""Emissao da senha temporaria pela Auth API (`issueTemporaryPassword`, TASK-AUTH-037).

Idempotente pela `Idempotency-Key`: a repeticao com a mesma chave nao gera outra senha
nem outro e-mail e devolve o `expiresAt` original. Queda de conexao, timeout e HTTP 5xx
sao repetidos com a mesma chave ate `max_retries`; sem HTTP 200, o envio fica pendente.
`service_token` devolve o token de servico do ADR-031, que vai em `Authorization`
(SPEC-010, D11).
"""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import datetime
from urllib.parse import quote

import httpx
from sura_common.logging import build_log_record
from sura_common.tracing import CORRELATION_ID_HEADER

from users_api.application.errors import TemporaryPasswordUnavailableError
from users_api.infrastructure.clients.auth_api_permission_resolver import (
    DEPENDENCY_LOGGER_NAME,
    _json_stdout_logger,
)

ISSUE_PATH = "auth/users/{user_id}/temporary-password"
IDEMPOTENCY_KEY_HEADER = "Idempotency-Key"

logger = _json_stdout_logger(DEPENDENCY_LOGGER_NAME)


class AuthApiTemporaryPasswordIssuer:
    def __init__(
        self,
        client: httpx.Client,
        max_retries: int = 1,
        env: str = "local",
        service_token: Callable[[], str | None] | None = None,
    ) -> None:
        self._client = client
        self._max_retries = max_retries
        self._env = env
        self._service_token = service_token

    def issue(
        self,
        user_id: str,
        idempotency_key: str,
        correlation_id: str | None,
        purpose: str | None = None,
    ) -> datetime:
        headers = {IDEMPOTENCY_KEY_HEADER: idempotency_key}
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id
        token = self._service_token() if self._service_token is not None else None
        if token:
            headers["Authorization"] = f"Bearer {token}"
        path = ISSUE_PATH.format(user_id=quote(user_id, safe=""))
        # Sem finalidade, a chamada do convite continua sem corpo (SPEC-016, research D5).
        body = {"purpose": purpose} if purpose is not None else None

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.post(path, headers=headers, json=body)
            except httpx.HTTPError as exc:
                reason = type(exc).__name__
            else:
                if response.status_code == httpx.codes.OK:
                    expires_at = _expires_at(response)
                    if expires_at is not None:
                        return expires_at
                    self._log_failure("invalid_response", attempt, correlation_id)
                    break
                reason = f"http_{response.status_code}"
                # 4xx nao muda com a repeticao: o envio fica pendente.
                if response.status_code < 500:
                    self._log_failure(reason, attempt, correlation_id)
                    break

            self._log_failure(reason, attempt, correlation_id)

        raise TemporaryPasswordUnavailableError

    def _log_failure(self, reason: str, attempt: int, correlation_id: str | None) -> None:
        """Log JSON em camelCase (ADR-010), sem senha, token ou identificador do usuario."""

        record = build_log_record(
            level="WARNING",
            service="users-api",
            env=self._env,
            message="Falha na emissao da senha temporaria",
            eventType="dependency_failure",
            dependency="auth-api",
            reason=reason,
            attempt=attempt + 1,
            correlationId=correlation_id,
        )
        logger.warning(json.dumps(record, ensure_ascii=False))


def _expires_at(response: httpx.Response) -> datetime | None:
    try:
        raw = response.json()["data"]["expiresAt"]
        value = datetime.fromisoformat(raw)
    except (ValueError, KeyError, TypeError, AttributeError):
        return None

    return value if value.tzinfo is not None else None
