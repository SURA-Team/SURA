"""Entradas e saidas das mensagens e eventos em tempo real, em camelCase (ADR-010).

Formatos do Contrato OpenAPI de Chat (`Message`, `MessagePreview`, `RealtimeTicket`) e
do Contrato WebSocket do Chat (`message.created`, `connection.closing`, `pong`). O evento
leva a mensagem no mesmo formato da resposta de `sendMessage`.

A SPEC-031 acrescenta `kind` e o evento `message.updated`; a mensagem excluida e os campos
da edicao sao montados em `message_presenter.py` (pesquisa da SPEC-031, R1).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi.exceptions import RequestValidationError
from pydantic import Field, StringConstraints, field_validator

from chat_api.api.schemas.conversations import present_profile
from chat_api.api.schemas.link_previews import present_link_preview
from chat_api.api.schemas.message_presenter import (
    change_fields,
    present_deleted_message,
)
from chat_api.api.validation import StrictModel
from chat_api.application.message_service import (
    DEFAULT_PAGE_LIMIT,
    MAX_PAGE_LIMIT,
    MessageView,
)
from chat_api.application.profile_resolver import ChatProfile
from chat_api.application.realtime_connection_service import RealtimeTicketView
from chat_api.domain.link_preview import AttachedLinkPreview
from chat_api.domain.message import BODY_MAX_LENGTH, Message, MessageKind
from chat_api.domain.message_window import WindowFieldError, WindowQuery, window_query
from chat_api.settings import DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS

MESSAGE_CREATED = "message.created"
CONNECTION_CLOSING = "connection.closing"
PONG = "pong"


class SendMessageInput(StrictModel):
    """`SendMessageInput`. As regras do texto alem do tamanho ficam no dominio (R10)."""

    clientMessageId: uuid.UUID
    # SPEC-031: `kind` opcional (ausente vale `text`) e `body` obrigatorio so em `text`,
    # conferido no dominio (`validate_send_input`).
    body: Annotated[str, StringConstraints(min_length=1, max_length=BODY_MAX_LENGTH)] | None = None
    kind: MessageKind | None = None
    # SPEC-032: opcional, mas sem `null` (o contrato nao o aceita no envio).
    linkPreviewId: uuid.UUID | None = None

    @field_validator("linkPreviewId", mode="before")
    @classmethod
    def _link_preview_id_not_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("linkPreviewId nao aceita null.")
        return value


class MarkReadInput(StrictModel):
    lastReadSeq: int = Field(ge=0)


class MessagesQuery(StrictModel):
    """Consulta de `listConversationMessages`: um modo no maximo (SPEC-026, pesquisa R2)."""

    afterSeq: int | None = Field(default=None, ge=0)
    beforeSeq: int | None = Field(default=None, ge=1)
    aroundSeq: int | None = Field(default=None, ge=1)
    limit: int = Field(default=DEFAULT_PAGE_LIMIT, ge=1, le=MAX_PAGE_LIMIT)

    def window(self) -> WindowQuery:
        """Modo, ponto e tamanho pedidos. Dois modos ou mais: HTTP 400 `VALIDATION_ERROR`
        com `details.field` no segundo, na ordem `afterSeq`, `beforeSeq`, `aroundSeq`."""

        try:
            return window_query(
                after_seq=self.afterSeq,
                before_seq=self.beforeSeq,
                around_seq=self.aroundSeq,
                limit=self.limit,
            )
        except WindowFieldError as exc:
            raise RequestValidationError(
                [{"loc": ("query", exc.field), "msg": "Modo recusado.", "type": "value_error"}]
            ) from exc


def present_message(view: MessageView) -> dict[str, Any]:
    return _message_body(
        view.message,
        view.author,
        view.show_client_message_id,
        view.link_preview,
        edit_window_seconds=view.edit_window_seconds,
    )


def present_ticket(view: RealtimeTicketView) -> dict[str, Any]:
    return {
        "ticket": view.ticket,
        "url": view.url,
        "expiresAt": _datetime(view.expires_at),
        "connectionExpiresAt": _datetime(view.connection_expires_at),
    }


def message_created_event(
    message: Message,
    author: ChatProfile,
    with_client_message_id: bool,
    link_preview: AttachedLinkPreview | None = None,
    *,
    edit_window_seconds: int = DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS,
) -> dict[str, Any]:
    """`message.created`; `clientMessageId` so nas conexoes do autor."""

    return _event(
        MESSAGE_CREATED,
        {
            "message": _message_body(
                message,
                author,
                with_client_message_id,
                link_preview,
                edit_window_seconds=edit_window_seconds,
            )
        },
    )


def connection_closing_event(reason: str) -> dict[str, Any]:
    return _event(CONNECTION_CLOSING, {"reason": reason})


def pong_event() -> dict[str, Any]:
    return {"type": PONG}


def _message_body(
    message: Message,
    author: ChatProfile,
    with_client_message_id: bool,
    link_preview: AttachedLinkPreview | None = None,
    *,
    edit_window_seconds: int = DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS,
) -> dict[str, Any]:
    if message.is_deleted:
        # SPEC-031: a excluida sai so com a lista fechada de campos (R1).
        return present_deleted_message(
            message, present_profile(author), for_author=with_client_message_id
        )
    body: dict[str, Any] = {
        "id": message.id,
        "conversationId": message.conversation_id,
        "seq": message.seq,
        "author": present_profile(author),
        "body": message.body,
        "createdAt": _datetime(message.created_at),
    }
    if with_client_message_id:
        body["clientMessageId"] = message.client_message_id
    if link_preview is not None:
        body["linkPreview"] = present_link_preview(link_preview)
    body.update(
        change_fields(
            message, for_author=with_client_message_id, edit_window_seconds=edit_window_seconds
        )
    )
    return body


def _event(event_type: str, data: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": event_type,
        "eventId": str(uuid.uuid4()),
        "occurredAt": _datetime(datetime.now(UTC)),
        "data": data,
    }


def _datetime(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


MESSAGE_UPDATED = "message.updated"


def message_updated_event(
    message: Message,
    author: ChatProfile,
    with_client_message_id: bool,
    link_preview: AttachedLinkPreview | None = None,
    *,
    edit_window_seconds: int = DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS,
) -> dict[str, Any]:
    """`message.updated` (SPEC-031, R6): a mensagem como ficou, na mesma montagem da
    resposta; `clientMessageId` e `editableUntil` so nas conexoes do autor. A previa de
    link (SPEC-032) vai como ficou depois da edicao; a excluida nunca a leva (lista
    fechada)."""

    return _event(
        MESSAGE_UPDATED,
        {
            "message": _message_body(
                message,
                author,
                with_client_message_id,
                link_preview,
                edit_window_seconds=edit_window_seconds,
            )
        },
    )


class EditMessageInput(StrictModel):
    """`EditMessageInput` (SPEC-031, T038): o texto novo. Campo desconhecido e recusado
    (ADR-011); as regras do texto alem do tamanho ficam no dominio, como no envio (R10).

    SPEC-032 (T072): `linkPreviewId` opcional e aceita `null`; ausente e `null` tem
    sentidos diferentes (N12), e quem distingue e `link_preview_id_sent`."""

    body: Annotated[str, StringConstraints(min_length=1, max_length=BODY_MAX_LENGTH)]
    linkPreviewId: uuid.UUID | None = None

    @property
    def link_preview_id_sent(self) -> bool:
        return "linkPreviewId" in self.model_fields_set
