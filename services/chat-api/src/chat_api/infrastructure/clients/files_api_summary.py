"""`getFileSummary` e a situacao por `issueFileReadUrl` (contrato de Arquivos; SPEC-029).

Implementa a porta `FileSummaries`. As duas sao operacoes internas: so o token de servico
do Chat vai em `Authorization` (ADR-031), sem o access token de quem pediu, porque quem
autoriza o anexo e o Chat (ADR-054, item 6). Timeout, retentativa e circuit breaker vem
do `InternalHttpCaller` (HLD 5.4). O access token de quem pediu, quando ha, segue em
`X-Forwarded-Authorization`, como nos clientes existentes: o files-api o exige nas rotas
internas de `local` e `test`, onde o token de servico e dispensado.

- `getFileSummary`: 200 com o resumo, 404 quando o arquivo nao existe (`None`). Um 400
  recusa aquele identificador; para o Chat e o mesmo que nao existir.
- `issueFileReadUrl`: 200 com a URL e `expiresAt`, 409 em verificacao, 404 inexistente
  ou removido. A URL vale 15 minutos e nao e guardada (ADR-015).

O nome do arquivo e o `fileId` nunca vao ao log (ADR-060, item 6).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import httpx

from chat_api.application.errors import DependencyUnavailableError
from chat_api.application.ports.file_links import ReadUrlResult
from chat_api.domain.attachment import FileStatus, FileSummary, ReadUrlOutcome
from chat_api.infrastructure.clients.files_api_read_url import (
    READ_URL_PATH,
    _encode_path_segment,
    forwarded_user_headers,
)
from chat_api.infrastructure.clients.internal_http import InternalHttpCaller

SUMMARY_PATH = "files/{file_id}/summary"
NOT_FOUND_STATUS_CODES = frozenset({httpx.codes.NOT_FOUND, httpx.codes.BAD_REQUEST})


class FilesApiSummaryClient:
    """Resumo e situacao dos arquivos dos anexos, pelo Servico de Arquivos."""

    def __init__(self, caller: InternalHttpCaller) -> None:
        self._caller = caller

    def get_summary(
        self,
        file_id: str,
        correlation_id: str | None,
        *,
        access_token: str | None = None,
    ) -> FileSummary | None:
        response = self._caller.get(
            SUMMARY_PATH.format(file_id=_encode_path_segment(file_id)),
            headers=forwarded_user_headers(self._caller, access_token),
            correlation_id=correlation_id,
            accepted_status_codes=frozenset({httpx.codes.OK, *NOT_FOUND_STATUS_CODES}),
        )
        if response.status_code in NOT_FOUND_STATUS_CODES:
            self._caller.record_success()
            return None
        try:
            summary = _parse_summary(response.json())
        except (ValueError, KeyError, TypeError) as exc:
            self._caller.record_invalid_response(correlation_id, exc)
            raise DependencyUnavailableError(self._caller.dependency) from exc
        self._caller.record_success()
        return summary

    def read_url(
        self,
        file_id: str,
        correlation_id: str | None,
        *,
        access_token: str | None = None,
    ) -> ReadUrlResult:
        response = self._caller.get(
            READ_URL_PATH.format(file_id=_encode_path_segment(file_id)),
            headers=forwarded_user_headers(self._caller, access_token),
            correlation_id=correlation_id,
            accepted_status_codes=frozenset(
                {
                    httpx.codes.OK,
                    httpx.codes.CONFLICT,
                    httpx.codes.NOT_FOUND,
                    httpx.codes.BAD_REQUEST,
                }
            ),
        )
        if response.status_code == httpx.codes.CONFLICT:
            self._caller.record_success()
            return ReadUrlResult(ReadUrlOutcome.QUARANTINED)
        if response.status_code in NOT_FOUND_STATUS_CODES:
            self._caller.record_success()
            return ReadUrlResult(ReadUrlOutcome.NOT_FOUND)
        try:
            url, expires_at = _parse_read_url(response.json())
        except (ValueError, KeyError, TypeError) as exc:
            self._caller.record_invalid_response(correlation_id, exc)
            raise DependencyUnavailableError(self._caller.dependency) from exc
        self._caller.record_success()
        return ReadUrlResult(ReadUrlOutcome.RELEASED, url=url, expires_at=expires_at)


def _parse_summary(body: Any) -> FileSummary:
    data = body["data"]
    size = data["sizeBytes"]
    if not isinstance(size, int) or isinstance(size, bool):
        raise TypeError("sizeBytes deve ser inteiro.")
    name = data.get("name")
    if name is not None and not isinstance(name, str):
        raise TypeError("name deve ser texto.")
    return FileSummary(
        id=_text(data["id"]),
        purpose=_text(data["purpose"]),
        content_type=_text(data["contentType"]),
        size_bytes=size,
        status=FileStatus(data["status"]),
        uploaded_by_id=_text(data["uploadedById"]),
        name=name,
    )


def _parse_read_url(body: Any) -> tuple[str, datetime]:
    data = body["data"]
    url = data["url"]
    if not isinstance(url, str) or not url.startswith(("https://", "http://")):
        raise TypeError("url deve ser um endereco HTTP.")
    expires_at = datetime.fromisoformat(_text(data["expiresAt"]))
    if expires_at.tzinfo is None:
        raise ValueError("expiresAt sem fuso.")
    return url, expires_at


def _text(value: Any) -> str:
    if not isinstance(value, str) or not value:
        raise TypeError("valor deve ser texto.")
    return value
