"""Entradas e saidas das mensagens e eventos em tempo real, em camelCase (ADR-010).

Formatos do Contrato OpenAPI de Chat (`Message`, `MessagePreview`, `RealtimeTicket`) e
do Contrato WebSocket do Chat (`message.created`, `connection.closing`, `pong`). O evento
leva a mensagem no mesmo formato da resposta de `sendMessage`.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

from pydantic import Field, StringConstraints, field_validator

from chat_api.api.schemas.conversations import present_profile
from chat_api.api.schemas.link_previews import present_link_preview
from chat_api.api.validation import StrictModel
from chat_api.application.message_service import (
    DEFAULT_PAGE_LIMIT,
    MAX_PAGE_LIMIT,
    MessageView,
)
from chat_api.application.profile_resolver import ChatProfile
from chat_api.application.realtime_connection_service import RealtimeTicketView
from chat_api.domain.link_preview import AttachedLinkPreview
from chat_api.domain.message import BODY_MAX_LENGTH, Message

MESSAGE_CREATED = "message.created"
CONNECTION_CLOSING = "connection.closing"
PONG = "pong"


class SendMessageInput(StrictModel):
    """`SendMessageInput`. As regras do texto alem do tamanho ficam no dominio (R10)."""

    clientMessageId: uuid.UUID
    body: Annotated[str, StringConstraints(min_length=1, max_length=BODY_MAX_LENGTH)]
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
    afterSeq: int | None = Field(default=None, ge=0)
    limit: int = Field(default=DEFAULT_PAGE_LIMIT, ge=1, le=MAX_PAGE_LIMIT)


def present_message(view: MessageView) -> dict[str, Any]:
    return _message_body(
        view.message, view.author, view.show_client_message_id, view.link_preview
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
) -> dict[str, Any]:
    """`message.created`; `clientMessageId` so nas conexoes do autor."""

    return _event(
        MESSAGE_CREATED,
        {"message": _message_body(message, author, with_client_message_id, link_preview)},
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
) -> dict[str, Any]:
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
