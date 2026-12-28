"""Situacao da verificacao da foto de perfil por `issueFileReadUrl` (SPEC-017, T065).

`GET {base}/files/{fileId}/read-url`, como o Chat faz com a foto dos colegas. A resposta
diz a situacao da verificacao (ADR-023) sem guardar copia (data-model, secao 2):

- 200: `approved`;
- 409 `FILE_IN_QUARANTINE`: `verifying`;
- 404 `FILE_NOT_FOUND`: `rejected`;
- 400, 5xx, rede, circuito aberto ou token de servico indisponivel: sem situacao.

Timeout, retentativa e circuit breaker (HLD 5.4). Com o token de servico do users-api
(ADR-031), ele vai em `Authorization`, e o do usuario em `X-Forwarded-Authorization`;
sem o token de servico, o que so `local` e `test` aceitam, o do usuario vai em
`Authorization`. A URL devolvida nao e usada nem guardada.
"""

from __future__ import annotations

import json
from typing import Any
from urllib.parse import quote

import httpx
from sura_common.logging import build_log_record
from sura_common.service_auth import ServiceTokenProvider, ServiceTokenUnavailableError
from sura_common.tracing import CORRELATION_ID_HEADER

from users_api.application.ports.self_registration import (
    PHOTO_APPROVED,
    PHOTO_REJECTED,
    PHOTO_VERIFYING,
)
from users_api.infrastructure.clients.auth_api_permission_resolver import (
    DEPENDENCY_LOGGER_NAME,
    _json_stdout_logger,
)
from users_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)

READ_URL_PATH = "files/{file_id}/read-url"
# Destino (`aud`) do token de servico: o identificador do Servico de Arquivos.
FILES_AUDIENCE = "arquivos"
# Header do access token do usuario quando `Authorization` leva o token de servico.
USER_TOKEN_HEADER = "X-Forwarded-Authorization"
STATUS_BY_HTTP_CODE: dict[int, str] = {
    httpx.codes.OK: PHOTO_APPROVED,
    httpx.codes.CONFLICT: PHOTO_VERIFYING,
    httpx.codes.NOT_FOUND: PHOTO_REJECTED,
}

logger = _json_stdout_logger(DEPENDENCY_LOGGER_NAME)


class FilesApiProfilePhotoStatusClient:
    """Cliente HTTP sincrono de `issueFileReadUrl`, compartilhado pelo servico."""

    def __init__(
        self,
        client: httpx.Client,
        circuit_breaker: CircuitBreaker,
        max_retries: int = 1,
        env: str = "local",
        service_tokens: ServiceTokenProvider | None = None,
    ) -> None:
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._max_retries = max_retries
        self._env = env
        self._service_tokens = service_tokens

    def for_request(
        self, access_token: str, correlation_id: str | None
    ) -> FilesApiProfilePhotoStatuses:
        """Consultas ligadas ao token e a correlacao da requisicao em andamento."""

        return FilesApiProfilePhotoStatuses(self, access_token, correlation_id)

    def status(
        self, file_id: str, access_token: str, correlation_id: str | None
    ) -> str | None:
        headers: dict[str, str] = {}
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id
        # Antes do circuit breaker: `before_call` reserva a chamada de teste do circuito
        # meio aberto, e so `record_success` ou `record_failure` a liberam.
        if self._service_tokens is not None:
            try:
                token = self._service_tokens.token_for(FILES_AUDIENCE, correlation_id)
            except ServiceTokenUnavailableError as exc:
                self._log_failure(
                    "service_token_unavailable",
                    correlation_id,
                    statusCode=exc.status_code,
                    errorType=exc.error_type,
                )
                return None
            headers["Authorization"] = f"Bearer {token}"
            headers[USER_TOKEN_HEADER] = f"Bearer {access_token}"
        else:
            headers["Authorization"] = f"Bearer {access_token}"

        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError:
            self._log_failure("circuit_open", correlation_id)
            return None

        response = self._get_with_retry(file_id, headers, correlation_id)
        if response is None:
            return None

        status_code = response.status_code
        if status_code >= 500:
            self._circuit_breaker.record_failure()
            self._log_failure("http_status", correlation_id, statusCode=status_code)
            return None

        # O servico respondeu: nao conta como indisponibilidade no circuito.
        self._circuit_breaker.record_success()
        photo_status = STATUS_BY_HTTP_CODE.get(status_code)
        if photo_status is None:
            if status_code == httpx.codes.UNAUTHORIZED and self._service_tokens is not None:
                self._service_tokens.invalidate(FILES_AUDIENCE)
            self._log_failure("http_status", correlation_id, statusCode=status_code)

        return photo_status

    def _get_with_retry(
        self, file_id: str, headers: dict[str, str], correlation_id: str | None
    ) -> httpx.Response | None:
        path = READ_URL_PATH.format(file_id=_encode_path_segment(file_id))

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(path, headers=headers)
            except httpx.HTTPError as exc:
                if isinstance(exc, httpx.TransportError) and attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                self._log_failure("network_error", correlation_id, errorType=type(exc).__name__)
                return None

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
            operation="issueFileReadUrl",
            reason=reason,
            correlationId=correlation_id,
            **fields,
        )
        logger.warning(json.dumps(record, ensure_ascii=False))


class FilesApiProfilePhotoStatuses:
    """Implementa o port ProfilePhotoStatuses para uma requisicao."""

    def __init__(
        self,
        client: FilesApiProfilePhotoStatusClient,
        access_token: str,
        correlation_id: str | None,
    ) -> None:
        self._client = client
        self._access_token = access_token
        self._correlation_id = correlation_id

    def status(self, file_id: str) -> str | None:
        return self._client.status(file_id, self._access_token, self._correlation_id)


def _encode_path_segment(value: str) -> str:
    """Um unico segmento da rota: barras e pontos tambem sao codificados, para que um
    `photoFileId` como `../x` nao leve o token do usuario a outra rota."""

    return quote(value, safe="").replace(".", "%2E")
