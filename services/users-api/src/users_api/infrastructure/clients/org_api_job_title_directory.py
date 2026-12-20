"""Consulta do cargo em Estrutura Organizacional (`getJobTitle`, TASK-USER-010).

Timeout, retentativa so de leitura e circuit breaker (HLD 5.4). Repassa o Bearer de quem
chama, como o org-api faz nas consultas ao Servico de Usuarios, porque a autenticacao entre
servicos esta PENDENTE. So `JOB_TITLE_NOT_FOUND` conta como cargo inexistente, e 401 ou
403 e recusa de quem chama, com o 401 mantido como 401 (ADR-019, TASK-AUTH-028); qualquer
outra resposta sem o cargo e indisponibilidade, e nada e alterado.
"""

from __future__ import annotations

import json
from typing import Any
from urllib.parse import quote

import httpx
from sura_common.logging import build_log_record
from sura_common.tracing import CORRELATION_ID_HEADER

from users_api.application.ports.job_title_roles import (
    JobTitleDirectoryUnavailableError,
    JobTitleReadDeniedError,
)
from users_api.application.ports.permission_resolver import AccessTokenRejectedError
from users_api.infrastructure.clients.auth_api_permission_resolver import (
    DEPENDENCY_LOGGER_NAME,
    _json_stdout_logger,
)
from users_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)

JOB_TITLE_PATH = "job-titles/{job_title_id}"
JOB_TITLE_NOT_FOUND_CODE = "JOB_TITLE_NOT_FOUND"
REJECTED_STATUSES = frozenset({httpx.codes.UNAUTHORIZED, httpx.codes.FORBIDDEN})

logger = _json_stdout_logger(DEPENDENCY_LOGGER_NAME)


class OrgApiJobTitleDirectory:
    def __init__(
        self,
        client: httpx.Client,
        circuit_breaker: CircuitBreaker,
        max_retries: int = 1,
        env: str = "local",
    ) -> None:
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._max_retries = max_retries
        self._env = env

    def get_status(
        self, job_title_id: str, access_token: str, correlation_id: str | None
    ) -> str | None:
        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self._log_failure("circuit_open", correlation_id)
            raise JobTitleDirectoryUnavailableError from exc

        response = self._get_with_retry(job_title_id, access_token, correlation_id)

        if response.status_code == httpx.codes.NOT_FOUND and _error_code(response) == JOB_TITLE_NOT_FOUND_CODE:
            self._circuit_breaker.record_success()
            return None

        if response.status_code in REJECTED_STATUSES:
            # Respondeu, mas recusou quem chama: nao e falha do circuito nem indisponibilidade.
            self._circuit_breaker.record_success()
            self._log_failure("http_rejected", correlation_id, statusCode=response.status_code)
            if response.status_code == httpx.codes.UNAUTHORIZED:
                raise AccessTokenRejectedError
            raise JobTitleReadDeniedError

        if response.status_code != httpx.codes.OK:
            if response.status_code >= 500:
                self._circuit_breaker.record_failure()
            else:
                self._circuit_breaker.record_success()
            self._log_failure("http_status", correlation_id, statusCode=response.status_code)
            raise JobTitleDirectoryUnavailableError

        try:
            status = response.json()["data"]["status"]
            if not isinstance(status, str):
                raise TypeError("status deve ser texto.")
        except (ValueError, KeyError, TypeError) as exc:
            self._circuit_breaker.record_failure()
            self._log_failure("invalid_response", correlation_id, errorType=type(exc).__name__)
            raise JobTitleDirectoryUnavailableError from exc

        self._circuit_breaker.record_success()

        return status

    def _get_with_retry(
        self, job_title_id: str, access_token: str, correlation_id: str | None
    ) -> httpx.Response:
        path = JOB_TITLE_PATH.format(job_title_id=quote(job_title_id, safe=""))
        headers = {"Authorization": f"Bearer {access_token}"}
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(path, headers=headers)
            except httpx.HTTPError as exc:
                if isinstance(exc, httpx.TransportError) and attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                self._log_failure("network_error", correlation_id, errorType=type(exc).__name__)
                raise JobTitleDirectoryUnavailableError from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover

    def _log_failure(self, reason: str, correlation_id: str | None, **fields: Any) -> None:
        """Log JSON em camelCase (ADR-010), sem o token."""

        record = build_log_record(
            level="WARNING",
            service="users-api",
            env=self._env,
            message="Falha na chamada a dependencia",
            eventType="dependency_failure",
            dependency="org-api",
            reason=reason,
            correlationId=correlation_id,
            **fields,
        )
        logger.warning(json.dumps(record, ensure_ascii=False))


def _error_code(response: httpx.Response) -> str | None:
    try:
        code = response.json()["error"]["code"]
    except (ValueError, KeyError, TypeError):
        return None

    return code if isinstance(code, str) else None
