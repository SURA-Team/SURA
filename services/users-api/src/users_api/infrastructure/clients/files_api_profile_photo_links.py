"""Vinculo da foto de perfil por `linkFile` (ADR-015, TASK-USER-021).

`PUT {base}/files/{fileId}/links/userProfile/{userId}`, como o org-api faz com a foto da
propriedade (TASK-ORG-022). Timeout, retentativa e circuit breaker (HLD 5.4); a operacao
e idempotente, entao a retentativa e segura. Fora de `local` e `test`, leva o token de
servico do ADR-031 em `Authorization` e o do usuario em `X-Forwarded-Authorization`
(TASK-USER-034); sem o token de servico, o do usuario segue em `Authorization`.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any
from urllib.parse import quote

import httpx
from sura_common.logging import build_log_record
from sura_common.tracing import CORRELATION_ID_HEADER

from users_api.application.errors import InvalidFieldError, ProfilePhotoUnavailableError
from users_api.infrastructure.clients.auth_api_permission_resolver import (
    DEPENDENCY_LOGGER_NAME,
    _json_stdout_logger,
)
from users_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)
from users_api.infrastructure.clients.service_token import USER_TOKEN_HEADER

LINK_PATH = "files/{file_id}/links/userProfile/{user_id}"
PHOTO_FIELD = "photoFileId"

logger = _json_stdout_logger(DEPENDENCY_LOGGER_NAME)


class FilesApiProfilePhotoLinksClient:
    """Cliente HTTP sincrono de `linkFile`, compartilhado pelo servico."""

    def __init__(
        self,
        client: httpx.Client,
        circuit_breaker: CircuitBreaker,
        max_retries: int = 1,
        env: str = "local",
        service_token: Callable[[], str | None] | None = None,
    ) -> None:
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._service_token = service_token
        self._max_retries = max_retries
        self._env = env

    def for_request(
        self, access_token: str, correlation_id: str | None
    ) -> FilesApiProfilePhotoLinks:
        """Vinculos ligados ao token e a correlacao da requisicao em andamento."""

        return FilesApiProfilePhotoLinks(self, access_token, correlation_id)

    def link(
        self,
        file_id: str,
        user_id: str,
        access_token: str,
        correlation_id: str | None,
    ) -> None:
        """404 e 400 recusam o `photoFileId`; 5xx, rede e circuito aberto, indisponivel."""

        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self._log_failure("circuit_open", correlation_id)
            raise ProfilePhotoUnavailableError from exc

        response = self._put_with_retry(file_id, user_id, access_token, correlation_id)
        status_code = response.status_code

        if httpx.codes.is_success(status_code):
            self._circuit_breaker.record_success()
            return

        self._log_failure("http_status", correlation_id, statusCode=status_code)
        if status_code >= 500:
            self._circuit_breaker.record_failure()
            raise ProfilePhotoUnavailableError

        # O servico respondeu: nao conta como indisponibilidade no circuito.
        self._circuit_breaker.record_success()
        if status_code in (httpx.codes.NOT_FOUND, httpx.codes.BAD_REQUEST):
            raise InvalidFieldError(PHOTO_FIELD)

        raise ProfilePhotoUnavailableError

    def _put_with_retry(
        self,
        file_id: str,
        user_id: str,
        access_token: str,
        correlation_id: str | None,
    ) -> httpx.Response:
        token = self._service_token() if self._service_token is not None else None
        if token:
            headers = {
                "Authorization": f"Bearer {token}",
                USER_TOKEN_HEADER: f"Bearer {access_token}",
            }
        else:
            headers = {"Authorization": f"Bearer {access_token}"}
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id
        path = LINK_PATH.format(
            file_id=_encode_path_segment(file_id), user_id=_encode_path_segment(user_id)
        )

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.put(path, headers=headers)
            except httpx.HTTPError as exc:
                if isinstance(exc, httpx.TransportError) and attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                self._log_failure("network_error", correlation_id, errorType=type(exc).__name__)
                raise ProfilePhotoUnavailableError from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover

    def _log_failure(self, reason: str, correlation_id: str | None, **fields: Any) -> None:
        """Log JSON em camelCase (ADR-010), sem o token nem o identificador do arquivo."""

        record = build_log_record(
            level="WARNING",
            service="users-api",
            env=self._env,
            message="Falha na chamada a dependencia",
            eventType="dependency_failure",
            dependency="files-api",
            reason=reason,
            correlationId=correlation_id,
            **fields,
        )
        logger.warning(json.dumps(record, ensure_ascii=False))


class FilesApiProfilePhotoLinks:
    """Implementa o port ProfilePhotoLinks para uma requisicao."""

    def __init__(
        self,
        client: FilesApiProfilePhotoLinksClient,
        access_token: str,
        correlation_id: str | None,
    ) -> None:
        self._client = client
        self._access_token = access_token
        self._correlation_id = correlation_id

    def link(self, file_id: str, user_id: str) -> None:
        self._client.link(file_id, user_id, self._access_token, self._correlation_id)


def _encode_path_segment(value: str) -> str:
    """Um unico segmento da rota, como no org-api: barras e pontos tambem sao codificados,
    para que um `photoFileId` como `../x` nao leve o token do usuario a outra rota."""

    return quote(value, safe="").replace(".", "%2E")
