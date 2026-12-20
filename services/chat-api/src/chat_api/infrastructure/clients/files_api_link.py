"""`linkFile` e `unlinkFile` com `resourceType: chatMessage` (contrato de Arquivos; SPEC-029).

Implementa a porta `FileLinks`. O recurso e a mensagem (`resourceId` e o `messageId`
gerado antes da gravacao, A2) e `authorUserId` leva quem escreveu: o Servico de Arquivos
so vincula o `chatAttachment` enviado por essa pessoa e responde 404 aos demais casos,
sem revelar que o arquivo existe (ADR-054, item 11). As duas operacoes sao idempotentes,
entao a retentativa do `InternalHttpCaller` e segura (R2). So o token de servico do Chat
vai em `Authorization` (ADR-031).
"""

from __future__ import annotations

import httpx

from chat_api.infrastructure.clients.files_api_read_url import (
    _encode_path_segment,
    forwarded_user_headers,
)
from chat_api.infrastructure.clients.internal_http import InternalHttpCaller

LINK_PATH = "files/{file_id}/links/chatMessage/{message_id}"
AUTHOR_PARAM = "authorUserId"
# 404 e 400 recusam aquele arquivo: para o envio, e o arquivo que nao pode ser anexado.
REFUSED_STATUS_CODES = frozenset({httpx.codes.NOT_FOUND, httpx.codes.BAD_REQUEST})


class FilesApiLinkClient:
    """Vinculo dos arquivos as mensagens, pelo Servico de Arquivos."""

    def __init__(self, caller: InternalHttpCaller) -> None:
        self._caller = caller

    def link(
        self,
        file_id: str,
        message_id: str,
        author_user_id: str,
        correlation_id: str | None,
        *,
        access_token: str | None = None,
    ) -> bool:
        response = self._caller.request(
            "PUT",
            _path(file_id, message_id),
            params=[(AUTHOR_PARAM, author_user_id)],
            headers=forwarded_user_headers(self._caller, access_token),
            correlation_id=correlation_id,
            accepted_status_codes=frozenset(
                {httpx.codes.NO_CONTENT, *REFUSED_STATUS_CODES}
            ),
        )
        self._caller.record_success()
        return response.status_code == httpx.codes.NO_CONTENT

    def unlink(
        self,
        file_id: str,
        message_id: str,
        correlation_id: str | None,
        *,
        access_token: str | None = None,
    ) -> None:
        # 404: o arquivo ja nao existe, e nao ha vinculo a desfazer (R6).
        self._caller.request(
            "DELETE",
            _path(file_id, message_id),
            headers=forwarded_user_headers(self._caller, access_token),
            correlation_id=correlation_id,
            accepted_status_codes=frozenset(
                {httpx.codes.NO_CONTENT, *REFUSED_STATUS_CODES}
            ),
        )
        self._caller.record_success()


def _path(file_id: str, message_id: str) -> str:
    return LINK_PATH.format(
        file_id=_encode_path_segment(file_id),
        message_id=_encode_path_segment(message_id),
    )
