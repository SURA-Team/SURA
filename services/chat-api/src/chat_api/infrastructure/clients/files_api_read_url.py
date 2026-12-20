"""URL assinada de leitura da foto de perfil pelo `issueFileReadUrl` (contrato de Arquivos).

Uma chamada por arquivo, com timeout, retentativa e circuit breaker (HLD 5.4). O Chat e
consumidor da operacao desde a SPEC-022. O access token de quem consulta e repassado
quando existe: com o token de servico do Chat em `Authorization` (ADR-031, T086), ele vai
em `X-Forwarded-Authorization`; sem o token de servico, o que so `local` e `test`
aceitam, vai em `Authorization`, como antes do ADR-031.
A URL vale 15 minutos e nao e guardada alem disso (ADR-015).
"""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

import httpx

from chat_api.application.errors import DependencyUnavailableError
from chat_api.infrastructure.clients.dependency_failure_log import HTTP_STATUS
from chat_api.infrastructure.clients.internal_http import InternalHttpCaller

READ_URL_PATH = "files/{file_id}/read-url"
# Header do access token do usuario quando `Authorization` leva o token de servico
# (contrato de Arquivos, `issueFileReadUrl`).
USER_TOKEN_HEADER = "X-Forwarded-Authorization"
# 404 (`FILE_NOT_FOUND`) e 409 (`FILE_IN_QUARANTINE`): nao ha conteudo a servir, e a foto
# sai sem URL, sem falha do servico. 400 recusa aquele identificador: a foto tambem sai
# sem URL, e o log aponta o caso.
NO_CONTENT_STATUS_CODES = frozenset({httpx.codes.NOT_FOUND, httpx.codes.CONFLICT})
INVALID_FILE_ID_STATUS_CODES = frozenset({httpx.codes.BAD_REQUEST})


class FilesApiReadUrlClient:
    """Implementa a porta `FileReadUrls` sobre o Servico de Arquivos."""

    def __init__(self, caller: InternalHttpCaller) -> None:
        self._caller = caller

    def issue_read_url(
        self, file_id: str, access_token: str | None, correlation_id: str | None
    ) -> str | None:
        if not file_id:
            return None

        headers: dict[str, str] = {}
        if access_token:
            header = (
                USER_TOKEN_HEADER
                if self._caller.sends_service_token
                else "Authorization"
            )
            headers[header] = f"Bearer {access_token}"
        response = self._caller.get(
            READ_URL_PATH.format(file_id=_encode_path_segment(file_id)),
            headers=headers,
            correlation_id=correlation_id,
            accepted_status_codes=frozenset(
                {
                    httpx.codes.OK,
                    *NO_CONTENT_STATUS_CODES,
                    *INVALID_FILE_ID_STATUS_CODES,
                }
            ),
        )

        if response.status_code in NO_CONTENT_STATUS_CODES:
            self._caller.record_success()
            return None
        if response.status_code in INVALID_FILE_ID_STATUS_CODES:
            self._caller.record_success()
            self._caller.failure_log.record(
                HTTP_STATUS, correlation_id, status_code=response.status_code
            )
            return None

        try:
            url = _parse_read_url(response.json())
        except (ValueError, KeyError, TypeError) as exc:
            self._caller.record_invalid_response(correlation_id, exc)
            raise DependencyUnavailableError(self._caller.dependency) from exc

        self._caller.record_success()
        return url


def _encode_path_segment(file_id: str) -> str:
    """Codifica o `photoFileId` como um unico segmento da rota.

    Barras e pontos tambem sao codificados, para que um valor como `../users` nao leve a
    chamada, com o token do usuario, para outra rota do Servico de Arquivos.
    """

    return quote(file_id, safe="").replace(".", "%2E")


def _parse_read_url(body: Any) -> str:
    url = body["data"]["url"]
    if not isinstance(url, str) or not url.startswith(("https://", "http://")):
        raise TypeError("url deve ser um endereco HTTP.")
    return url


def forwarded_user_headers(
    caller: InternalHttpCaller, access_token: str | None
) -> dict[str, str]:
    """O access token de quem pediu, quando ha: em `X-Forwarded-Authorization` com o
    token de servico do Chat em `Authorization` (ADR-031), ou em `Authorization` sem ele,
    o que so `local` e `test` aceitam. Usado tambem pelos clientes da SPEC-029."""

    if not access_token:
        return {}
    header = USER_TOKEN_HEADER if caller.sends_service_token else "Authorization"
    return {header: f"Bearer {access_token}"}
