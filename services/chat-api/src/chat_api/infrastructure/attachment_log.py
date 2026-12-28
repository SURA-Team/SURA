"""Log tecnico dos anexos (SPEC-029, T014; pesquisa R9).

Uma linha JSON por envio com anexo, por mudanca de estado e por rodada de desvinculos, com
`action`, `correlationId`, `conversationId`, `messageId`, tipo, quantidade e `outcome`.
**Nunca** o nome do arquivo, o `fileId`, a legenda nem a URL (ADR-060, item 6; plano,
"Restricoes"). Enviar anexo nao e evento de auditoria (ADR-008); a reprovacao na
verificacao e evento de seguranca do Servico de Arquivos (ADR-023), nao do Chat.
"""

from __future__ import annotations

import json
import logging

from sura_common.logging import build_log_record

from chat_api.infrastructure.json_logging import json_stdout_logger

ATTACHMENT_LOGGER_NAME = "chat_api.attachments"
SERVICE_NAME = "chat-api"
SEND_EVENT = "chat_attachment_send"
STATUS_EVENT = "chat_attachment_status"
URL_EVENT = "chat_attachment_url"
UNLINK_EVENT = "chat_attachment_unlink"


class AttachmentLog:
    """Implementa a porta `AttachmentLogPort` (`application/attachment_service.py`)."""

    def __init__(
        self, env: str = "local", logger: logging.Logger | None = None
    ) -> None:
        self._env = env
        self._logger = logger or json_stdout_logger(ATTACHMENT_LOGGER_NAME)

    def send(
        self,
        *,
        correlation_id: str | None,
        conversation_id: str,
        message_id: str | None,
        attachment_type: str,
        count: int,
        outcome: str,
    ) -> None:
        self._write(
            "INFO",
            "Envio de mensagem com anexo",
            SEND_EVENT,
            correlationId=correlation_id,
            action="sendMessage",
            conversationId=conversation_id,
            messageId=message_id,
            attachmentType=attachment_type,
            count=count,
            outcome=outcome,
        )

    def status_changed(
        self,
        *,
        correlation_id: str | None,
        conversation_id: str,
        message_id: str,
        attachment_id: str,
        attachment_type: str,
        status: str,
        expired: bool,
    ) -> None:
        # Sem resposta da verificacao no prazo: alerta (pesquisa R4).
        self._write(
            "WARNING" if expired else "INFO",
            (
                "Anexo reprovado sem resposta da verificacao no prazo"
                if expired
                else "Estado do anexo mudou"
            ),
            STATUS_EVENT,
            correlationId=correlation_id,
            action="verifyAttachment",
            conversationId=conversation_id,
            messageId=message_id,
            attachmentId=attachment_id,
            attachmentType=attachment_type,
            outcome=status,
            expired=expired,
        )

    def url_issued(
        self,
        *,
        correlation_id: str | None,
        conversation_id: str,
        message_id: str,
        outcome: str,
    ) -> None:
        self._write(
            "INFO",
            "Acesso ao conteudo do anexo",
            URL_EVENT,
            correlationId=correlation_id,
            action="getMessageAttachmentUrl",
            conversationId=conversation_id,
            messageId=message_id,
            outcome=outcome,
        )

    def unlinks(
        self, *, correlation_id: str | None, done: int, pending: int, origin: str
    ) -> None:
        self._write(
            "WARNING" if pending else "INFO",
            "Desvinculo dos anexos no Servico de Arquivos",
            UNLINK_EVENT,
            correlationId=correlation_id,
            action="unlinkFile",
            origin=origin,
            done=done,
            pending=pending,
        )

    def _write(
        self, level: str, message: str, event_type: str, **fields: object
    ) -> None:
        record = build_log_record(
            level=level,
            service=SERVICE_NAME,
            env=self._env,
            message=message,
            eventType=event_type,
            **fields,
        )
        self._logger.info(json.dumps(record, ensure_ascii=False))
