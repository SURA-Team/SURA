"""URL de leitura da foto pelo `issueFileReadUrl` do Servico de Arquivos (ADR-015).

Uma chamada por arquivo, com timeout, retentativa e circuit breaker (HLD 5.4).
Fora de `local` e `test`, leva o token de servico do ADR-031 em `Authorization` e o do
usuario em `X-Forwarded-Authorization` (TASK-USER-034).
A URL nao e guardada: cada leitura da propriedade pede uma nova, que vale 15 minutos.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any
from urllib.parse import quote

import httpx
from sura_common.tracing import CORRELATION_ID_HEADER

from org_api.application.ports.photo_url_resolver import PhotoUrlUnavailableError
from org_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)
from org_api.infrastructure.clients.dependency_failure_log import (
    CIRCUIT_OPEN,
    HTTP_STATUS,
    INVALID_RESPONSE,
    NETWORK_ERROR,
    DependencyFailureLog,
)
from org_api.infrastructure.clients.service_token import internal_call_headers

READ_URL_PATH = "files/{file_id}/read-url"

# 404 (FILE_NOT_FOUND) e 409 (FILE_IN_QUARANTINE) sao situacoes do arquivo previstas
# no contrato: nao ha conteudo a servir, e a foto sai sem URL, sem falha do servico.
NO_CONTENT_STATUS_CODES = frozenset({httpx.codes.NOT_FOUND, httpx.codes.CONFLICT})

# 400 (ValidationError) recusa o `fileId` da propriedade, guardado como recebido: o
# problema e daquele identificador, e nao do servico. A foto sai sem URL, as demais
# fotos da resposta seguem sendo pedidas, e o log aponta o identificador recusado.
INVALID_FILE_ID_STATUS_CODES = frozenset({httpx.codes.BAD_REQUEST})


class FilesApiReadUrlClient:
    """Cliente HTTP sincrono de `issueFileReadUrl`, compartilhado pelo servico.

    O circuit breaker e unico para todas as requisicoes: depois das falhas seguidas, o
    Servico de Arquivos deixa de ser chamado ate o fim do intervalo de reabertura.
    """

    def __init__(
        self,
        client: httpx.Client,
        circuit_breaker: CircuitBreaker,
        max_retries: int = 1,
        failure_log: DependencyFailureLog | None = None,
        service_token: Callable[[], str | None] | None = None,
    ) -> None:
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._service_token = service_token
        self._max_retries = max_retries
        self._failure_log = failure_log or DependencyFailureLog("files-api")

    def for_request(
        self,
        access_token: str,
        correlation_id: str | None,
    ) -> FilesApiPhotoUrlResolver:
        """Resolvedor ligado ao token e a correlacao da requisicao em andamento."""

        return FilesApiPhotoUrlResolver(self, access_token, correlation_id)

    def issue_read_url(
        self,
        file_id: str,
        access_token: str,
        correlation_id: str | None,
    ) -> str | None:
        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self._failure_log.record(CIRCUIT_OPEN, correlation_id)
            raise PhotoUrlUnavailableError from exc

        response = self._get_with_retry(file_id, access_token, correlation_id)

        if response.status_code in NO_CONTENT_STATUS_CODES:
            self._circuit_breaker.record_success()
            return None

        if response.status_code in INVALID_FILE_ID_STATUS_CODES:
            self._circuit_breaker.record_success()
            self._failure_log.record(
                HTTP_STATUS, correlation_id, status_code=response.status_code
            )
            return None

        if response.status_code != httpx.codes.OK:
            if response.status_code >= 500:
                self._circuit_breaker.record_failure()
            else:
                # O servico respondeu, mas recusou a consulta (token): a URL
                # nao sai, sem contar falha de disponibilidade.
                self._circuit_breaker.record_success()
            self._failure_log.record(
                HTTP_STATUS, correlation_id, status_code=response.status_code
            )
            raise PhotoUrlUnavailableError

        try:
            url = _parse_read_url(response.json())
        except (ValueError, KeyError, TypeError) as exc:
            self._circuit_breaker.record_failure()
            self._failure_log.record(
                INVALID_RESPONSE, correlation_id, error_type=type(exc).__name__
            )
            raise PhotoUrlUnavailableError from exc

        self._circuit_breaker.record_success()

        return url

    def _get_with_retry(
        self,
        file_id: str,
        access_token: str,
        correlation_id: str | None,
    ) -> httpx.Response:
        headers = internal_call_headers(access_token, self._service_token)
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id
        path = READ_URL_PATH.format(file_id=_encode_path_segment(file_id))

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(path, headers=headers)
            except httpx.TransportError as exc:
                if attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                self._failure_log.record(
                    NETWORK_ERROR, correlation_id, error_type=type(exc).__name__
                )
                raise PhotoUrlUnavailableError from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover


class FilesApiPhotoUrlResolver:
    """Implementa o port PhotoUrlResolver para uma requisicao."""

    def __init__(
        self,
        client: FilesApiReadUrlClient,
        access_token: str,
        correlation_id: str | None,
    ) -> None:
        self._client = client
        self._access_token = access_token
        self._correlation_id = correlation_id

    def resolve_read_url(self, file_id: str) -> str | None:
        if not file_id:
            return None

        return self._client.issue_read_url(file_id, self._access_token, self._correlation_id)


def _encode_path_segment(file_id: str) -> str:
    """Codifica o `photoFileId` recebido do cliente como um unico segmento da rota.

    Barras e pontos tambem sao codificados, para que um valor como `../users` nao
    leve a chamada, com o token do usuario, para outra rota do Servico de Arquivos.
    """

    return quote(file_id, safe="").replace(".", "%2E")


def _parse_read_url(body: Any) -> str:
    url = body["data"]["url"]
    if not isinstance(url, str) or not url.startswith(("https://", "http://")):
        raise TypeError("url deve ser um endereco HTTP.")

    return url
