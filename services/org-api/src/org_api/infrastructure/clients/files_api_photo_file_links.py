"""Vinculo da foto da propriedade por `linkFile` e `unlinkFile` (TASK-ORG-022, ADR-015).

Timeout, retentativa e circuit breaker como no cliente de `issueFileReadUrl` (HLD 5.4).
As duas operacoes sao idempotentes, entao a retentativa e segura. Fora de `local` e
`test`, leva o token de servico do ADR-031 em `Authorization` e o do usuario em
`X-Forwarded-Authorization` (TASK-USER-034).
"""

from __future__ import annotations

from collections.abc import Callable
from urllib.parse import quote

import httpx
from sura_common.tracing import CORRELATION_ID_HEADER

from org_api.application.ports.photo_file_links import (
    FILE_NOT_FOUND,
    FILES_API_UNAVAILABLE,
    PhotoFileLinkError,
)
from org_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)
from org_api.infrastructure.clients.dependency_failure_log import (
    CIRCUIT_OPEN,
    HTTP_STATUS,
    NETWORK_ERROR,
    DependencyFailureLog,
)
from org_api.infrastructure.clients.service_token import internal_call_headers

LINK_PATH = "files/{file_id}/links/{resource_type}/{resource_id}"
PROPERTY_RESOURCE_TYPE = "property"

# 400 recusa o `photoFileId` guardado como recebido, e 401 recusa o token enviado:
# o servico respondeu, entao nao contam como indisponibilidade no circuito.
INVALID_FILE_ID = "invalid_file_id"
REQUEST_REJECTED = "request_rejected"


class FilesApiPhotoFileLinksClient:
    """Cliente HTTP sincrono de `linkFile` e `unlinkFile`, compartilhado pelo servico."""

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
    ) -> FilesApiPhotoFileLinks:
        """Vinculos ligados ao token e a correlacao da requisicao em andamento."""

        return FilesApiPhotoFileLinks(self, access_token, correlation_id)

    def link(
        self,
        file_id: str,
        property_id: str,
        access_token: str,
        correlation_id: str | None,
    ) -> None:
        """`PUT` do vinculo; 404 `FILE_NOT_FOUND` vira falha com o motivo do arquivo."""

        response = self._send("PUT", file_id, property_id, access_token, correlation_id)
        if response.status_code == httpx.codes.NOT_FOUND:
            self._circuit_breaker.record_success()
            self._failure_log.record(
                HTTP_STATUS, correlation_id, status_code=response.status_code
            )
            raise PhotoFileLinkError(FILE_NOT_FOUND)

        self._finish(response, correlation_id)

    def unlink(
        self,
        file_id: str,
        property_id: str,
        access_token: str,
        correlation_id: str | None,
    ) -> None:
        """`DELETE` do vinculo; 404 indica arquivo inexistente, sem vinculo a desfazer."""

        response = self._send("DELETE", file_id, property_id, access_token, correlation_id)
        if response.status_code == httpx.codes.NOT_FOUND:
            # Sem arquivo, nao ha vinculo nem orfao: o resultado pedido ja vale.
            self._circuit_breaker.record_success()
            return

        self._finish(response, correlation_id)

    def _finish(self, response: httpx.Response, correlation_id: str | None) -> None:
        status_code = response.status_code
        if httpx.codes.is_success(status_code):
            self._circuit_breaker.record_success()
            return

        self._failure_log.record(HTTP_STATUS, correlation_id, status_code=status_code)

        if status_code >= 500:
            self._circuit_breaker.record_failure()
            raise PhotoFileLinkError(FILES_API_UNAVAILABLE)

        self._circuit_breaker.record_success()
        if status_code == httpx.codes.BAD_REQUEST:
            raise PhotoFileLinkError(INVALID_FILE_ID)

        raise PhotoFileLinkError(REQUEST_REJECTED)

    def _send(
        self,
        method: str,
        file_id: str,
        property_id: str,
        access_token: str,
        correlation_id: str | None,
    ) -> httpx.Response:
        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            self._failure_log.record(CIRCUIT_OPEN, correlation_id)
            raise PhotoFileLinkError(FILES_API_UNAVAILABLE) from exc

        headers = internal_call_headers(access_token, self._service_token)
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id
        path = LINK_PATH.format(
            file_id=_encode_path_segment(file_id),
            resource_type=PROPERTY_RESOURCE_TYPE,
            resource_id=_encode_path_segment(property_id),
        )

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.request(method, path, headers=headers)
            except httpx.TransportError as exc:
                if attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                self._failure_log.record(
                    NETWORK_ERROR, correlation_id, error_type=type(exc).__name__
                )
                raise PhotoFileLinkError(FILES_API_UNAVAILABLE) from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover


class FilesApiPhotoFileLinks:
    """Implementa o port PhotoFileLinks para uma requisicao."""

    def __init__(
        self,
        client: FilesApiPhotoFileLinksClient,
        access_token: str,
        correlation_id: str | None,
    ) -> None:
        self._client = client
        self._access_token = access_token
        self._correlation_id = correlation_id

    def link(self, file_id: str, property_id: str) -> None:
        self._client.link(file_id, property_id, self._access_token, self._correlation_id)

    def unlink(self, file_id: str, property_id: str) -> None:
        self._client.unlink(file_id, property_id, self._access_token, self._correlation_id)


def _encode_path_segment(value: str) -> str:
    """Codifica o valor como um unico segmento da rota, como no cliente de `issueFileReadUrl`.

    Barras e pontos tambem sao codificados, para que um `photoFileId` como `../users`
    nao leve a chamada, com o token do usuario, para outra rota do Servico de Arquivos.
    """

    return quote(value, safe="").replace(".", "%2E")
