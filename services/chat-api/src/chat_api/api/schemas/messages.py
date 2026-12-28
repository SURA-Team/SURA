"""Entradas e saidas das mensagens e eventos em tempo real, em camelCase (ADR-010).

Formatos do Contrato OpenAPI de Chat (`Message`, `MessagePreview`, `RealtimeTicket`) e
do Contrato WebSocket do Chat (`message.created`, `connection.closing`, `pong`). O evento
leva a mensagem no mesmo formato da resposta de `sendMessage`.

A SPEC-031 acrescenta `kind` e o evento `message.updated`; a mensagem excluida e os campos
da edicao sao montados em `message_presenter.py` (pesquisa da SPEC-031, R1).

A SPEC-025 acrescenta `deliveryStatus` (so para o autor, fora da mensagem excluida), no
grupo tambem `readCount` e `recipientsCount` (DEC-085 q1), o evento `receipt.updated`, so
as conexoes do autor, e "Informacoes da mensagem" (`MessageInfo`).
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Annotated, Any, Literal

from fastapi.exceptions import RequestValidationError
from pydantic import Field, StringConstraints, field_validator

from chat_api.api.schemas.conversations import present_profile
from chat_api.api.schemas.link_previews import present_link_preview
from chat_api.api.schemas.message_presenter import (
    change_fields,
    present_deleted_message,
    present_deletion,
)
from chat_api.api.validation import StrictModel
from chat_api.application.message_service import (
    DEFAULT_PAGE_LIMIT,
    MAX_PAGE_LIMIT,
    MessageView,
)
from chat_api.application.profile_resolver import ChatProfile
from chat_api.application.realtime_connection_service import RealtimeTicketView
from chat_api.application.receipt_fanout import ReceiptItem
from chat_api.application.receipt_service import MessageInfoView, MessageRecipientView
from chat_api.domain.attachment import Attachment, AttachmentInput, visible_attachments
from chat_api.domain.link_preview import AttachedLinkPreview
from chat_api.domain.mention import (
    MENTION_MIN_LENGTH,
    MENTIONS_MAX_ITEMS,
    MentionInput,
    MentionType,
)
from chat_api.domain.message import BODY_MAX_LENGTH, Message, MessageKind
from chat_api.domain.message_window import WindowFieldError, WindowQuery, window_query
from chat_api.domain.reaction import ReactionCount
from chat_api.domain.receipts import DeliveryStatus
from chat_api.domain.reply import ReplyQuote, ThreadSummary
from chat_api.settings import DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS

MESSAGE_CREATED = "message.created"
RECEIPT_UPDATED = "receipt.updated"
CONNECTION_CLOSING = "connection.closing"
PONG = "pong"


class MessageMentionInput(StrictModel):
    """`MessageMentionInput` (SPEC-030). `userId` obrigatorio em `user` e proibido em
    `everyone`, conferido no dominio (`validate_mentions`)."""

    type: Literal["user", "everyone"]
    userId: Annotated[str, StringConstraints(min_length=1, max_length=64)] | None = None
    offset: int = Field(ge=0)
    length: int = Field(ge=MENTION_MIN_LENGTH)

    def to_domain(self) -> MentionInput:
        return MentionInput(
            type=MentionType(self.type),
            offset=self.offset,
            length=self.length,
            user_id=self.userId,
        )


MentionList = Annotated[list[MessageMentionInput], Field(max_length=MENTIONS_MAX_ITEMS)]


def mention_inputs_of(
    items: list[MessageMentionInput] | None,
) -> tuple[MentionInput, ...]:
    return tuple(item.to_domain() for item in items) if items else ()


class SendMessageAttachmentInput(StrictModel):
    """`SendMessageAttachmentInput` (SPEC-029): o arquivo ja enviado ao Servico de
    Arquivos e, no audio, a duracao. As regras por `kind` ficam no dominio."""

    fileId: Annotated[str, StringConstraints(min_length=1, max_length=64)]
    durationSeconds: int | None = Field(default=None, ge=1, le=300)

    @field_validator("durationSeconds", mode="before")
    @classmethod
    def _duration_not_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("durationSeconds nao aceita null.")
        return value

    def to_domain(self) -> AttachmentInput:
        return AttachmentInput(
            file_id=self.fileId, duration_seconds=self.durationSeconds
        )


AttachmentList = Annotated[
    list[SendMessageAttachmentInput], Field(min_length=1, max_length=10)
]


def attachment_inputs_of(
    items: list[SendMessageAttachmentInput] | None,
) -> tuple[AttachmentInput, ...]:
    return tuple(item.to_domain() for item in items) if items else ()


class SendMessageInput(StrictModel):
    """`SendMessageInput`. As regras do texto alem do tamanho ficam no dominio (R10)."""

    clientMessageId: uuid.UUID
    # SPEC-031: `kind` opcional (ausente vale `text`) e `body` obrigatorio so em `text`,
    # conferido no dominio (`validate_send_input`).
    body: (
        Annotated[str, StringConstraints(min_length=1, max_length=BODY_MAX_LENGTH)]
        | None
    ) = None
    kind: MessageKind | None = None
    # SPEC-032: opcional, mas sem `null` (o contrato nao o aceita no envio).
    linkPreviewId: uuid.UUID | None = None
    # SPEC-030 (R3): ate 50 mencoes, so em `kind: text`; sem `null`.
    mentions: MentionList | None = None
    # SPEC-030 (R4 e R5): citacao ou resposta em thread, um so dos dois; sem `null`.
    replyToMessageId: uuid.UUID | None = None
    threadRootId: uuid.UUID | None = None
    # SPEC-030 (T061): figurinha da lista fechada, conferida no dominio; sem `null`.
    stickerId: Annotated[str, StringConstraints(max_length=16)] | None = None
    # SPEC-029: os anexos de `image`, `document` e `audio`; sem `null`.
    attachments: AttachmentList | None = None

    @field_validator(
        "linkPreviewId",
        "mentions",
        "replyToMessageId",
        "threadRootId",
        "stickerId",
        "attachments",
        mode="before",
    )
    @classmethod
    def _not_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("Campo nao aceita null.")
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
                [
                    {
                        "loc": ("query", exc.field),
                        "msg": "Modo recusado.",
                        "type": "value_error",
                    }
                ]
            ) from exc


def present_message(view: MessageView) -> dict[str, Any]:
    body = _message_body(
        view.message,
        view.author,
        view.show_client_message_id,
        view.link_preview,
        edit_window_seconds=view.edit_window_seconds,
        delivery_status=view.delivery_status,
        read_count=view.read_count,
        recipients_count=view.recipients_count,
        reply_to=present_reply_to(view.reply_to, view.reply_to_author),
        thread=view.thread,
    )
    # SPEC-030 (T008): a excluida sai so com a lista fechada da SPEC-031 (ADR-059).
    if view.reactions and not view.message.is_deleted:
        body["reactions"] = [present_reaction_summary(item) for item in view.reactions]
    return body


def present_reply_to(
    quote: ReplyQuote | None, author: ChatProfile | None
) -> dict[str, Any] | None:
    """`MessageReplyTo` (SPEC-030, R4): completa, so o aviso de exclusao ou indisponivel."""

    if quote is None:
        return None
    if quote.unavailable:
        return {"messageId": quote.message_id, "unavailable": True}
    if quote.deleted is not None:
        return {
            "messageId": quote.message_id,
            "seq": quote.seq,
            "deletion": present_deletion(quote.deleted),
        }
    body: dict[str, Any] = {"messageId": quote.message_id, "seq": quote.seq}
    if author is not None:
        body["author"] = present_profile(author)
    if quote.kind is not None:
        body["kind"] = quote.kind.value
    if quote.excerpt is not None:
        body["excerpt"] = quote.excerpt
    return body


def present_thread(thread: ThreadSummary) -> dict[str, Any]:
    """`MessageThread` (SPEC-030, R5)."""

    body: dict[str, Any] = {"replyCount": thread.reply_count}
    if thread.last_reply_at is not None:
        body["lastReplyAt"] = _datetime(thread.last_reply_at)
    return body


def present_reaction_summary(item: Any) -> dict[str, Any]:
    """`MessageReactionSummary` (SPEC-030)."""

    return {"emoji": item.emoji, "count": item.count, "reactedByMe": item.reacted_by_me}


def present_message_info(view: MessageInfoView) -> dict[str, Any]:
    """`MessageInfo` de `getMessageInfo` (SPEC-025, pesquisa R8)."""

    return {
        "messageId": view.message_id,
        "conversationId": view.conversation_id,
        "seq": view.seq,
        "deliveryStatus": view.delivery_status.value,
        "recipients": [_recipient(r) for r in view.recipients],
    }


def _recipient(recipient: MessageRecipientView) -> dict[str, Any]:
    body: dict[str, Any] = {"profile": present_profile(recipient.profile)}
    if recipient.delivered_at is not None:
        body["deliveredAt"] = _datetime(recipient.delivered_at)
    if recipient.read_at is not None:
        body["readAt"] = _datetime(recipient.read_at)
    if recipient.left_at is not None:
        body["leftAt"] = _datetime(recipient.left_at)
    return body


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
    delivery_status: DeliveryStatus | None = None,
    reply_to: ReplyQuote | None = None,
    reply_to_author: ChatProfile | None = None,
) -> dict[str, Any]:
    """`message.created`; `clientMessageId` e `deliveryStatus` (SPEC-025) so nas conexoes
    do autor. `reply_to` (SPEC-030) e a citacao como quem recebe a ve."""

    return _event(
        MESSAGE_CREATED,
        {
            "message": _message_body(
                message,
                author,
                with_client_message_id,
                link_preview,
                edit_window_seconds=edit_window_seconds,
                delivery_status=delivery_status,
                reply_to=present_reply_to(reply_to, reply_to_author),
            )
        },
    )


def receipt_updated_event(
    conversation_id: str, recipient_id: str, items: list[ReceiptItem]
) -> dict[str, Any]:
    """`receipt.updated` (SPEC-025, pesquisa R7): um destinatario e ate 100 mensagens do
    mesmo autor; quem divide em lotes e a distribuicao."""

    return _event(
        RECEIPT_UPDATED,
        {
            "conversationId": conversation_id,
            "recipientId": recipient_id,
            "items": [_receipt_item(item) for item in items],
        },
    )


def _receipt_item(item: ReceiptItem) -> dict[str, Any]:
    body: dict[str, Any] = {
        "messageId": item.message_id,
        "seq": item.seq,
        "deliveryStatus": item.delivery_status.value,
        "deliveredAt": _datetime(item.delivered_at),
    }
    if item.read_at is not None:
        body["readAt"] = _datetime(item.read_at)
    body.update(_counts(item.read_count, item.recipients_count))
    return body


def _counts(read_count: int | None, recipients_count: int | None) -> dict[str, int]:
    """`readCount` e `recipientsCount` (DEC-085 q1), so quando vieram os dois (grupo)."""

    if read_count is None or recipients_count is None:
        return {}
    return {"readCount": read_count, "recipientsCount": recipients_count}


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
    delivery_status: DeliveryStatus | None = None,
    read_count: int | None = None,
    recipients_count: int | None = None,
    reply_to: dict[str, Any] | None = None,
    thread: ThreadSummary | None = None,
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
        "createdAt": _datetime(message.created_at),
    }
    # `body` so existe com texto (contrato: figurinha e aviso de tarefa vem sem ele).
    if message.body is not None:
        body["body"] = message.body
    # SPEC-029 (T012; R1 e R4): os anexos na ordem do envio, sem URL e sem `fileId`; o
    # reprovado so para o autor. Sem nenhum visivel, o campo fica ausente (`minItems: 1`).
    if message.attachments:
        attachments = visible_attachments(
            message.attachments, for_author=with_client_message_id
        )
        if attachments:
            body["attachments"] = [present_attachment(item) for item in attachments]
    if with_client_message_id:
        body["clientMessageId"] = message.client_message_id
    if link_preview is not None:
        body["linkPreview"] = present_link_preview(link_preview)
    # SPEC-030 (T036): as mencoes como foram gravadas, na resposta e nos eventos; a
    # excluida ja saiu acima, sem elas (ADR-059).
    if message.mentions:
        body["mentions"] = [dict(item) for item in message.mentions]
    # SPEC-030 (T051): a citacao como quem le a ve, a thread a que a resposta pertence e o
    # resumo da thread na raiz.
    if reply_to is not None:
        body["replyTo"] = reply_to
    if message.thread_root_id is not None:
        body["threadRootId"] = message.thread_root_id
    # SPEC-030 (T061): a figurinha sai como `sticker.id`; a excluida ja saiu acima, sem ela.
    if message.kind is MessageKind.STICKER and message.sticker_id is not None:
        body["sticker"] = {"id": message.sticker_id}
    # SPEC-030 (T076): o aviso "criou a tarefa" leva a tarefa e o titulo da epoca.
    if message.kind is MessageKind.TASK_CREATED and message.task_id is not None:
        body["task"] = {"taskId": message.task_id, "title": message.task_title or ""}
    if thread is not None and thread.reply_count > 0:
        body["thread"] = present_thread(thread)
    body.update(
        change_fields(
            message,
            for_author=with_client_message_id,
            edit_window_seconds=edit_window_seconds,
        )
    )
    if delivery_status is not None and with_client_message_id:
        body["deliveryStatus"] = delivery_status.value
        body.update(_counts(read_count, recipients_count))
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
REACTIONS_UPDATED = "message.reactionsUpdated"


def reactions_updated_event(
    conversation_id: str,
    message_id: str,
    counts: Sequence[ReactionCount],
    actor_user_id: str,
    emoji: str | None,
) -> dict[str, Any]:
    """`message.reactionsUpdated` (SPEC-030, R2): as contagens em ordem, sem
    `reactedByMe`, e quem mudou, com o emoji que ficou (nulo ao retirar)."""

    return _event(
        REACTIONS_UPDATED,
        {
            "conversationId": conversation_id,
            "messageId": message_id,
            "reactions": [{"emoji": c.emoji, "count": c.count} for c in counts],
            "actor": {"userId": actor_user_id, "emoji": emoji},
        },
    )


def message_updated_event(
    message: Message,
    author: ChatProfile,
    with_client_message_id: bool,
    link_preview: AttachedLinkPreview | None = None,
    *,
    edit_window_seconds: int = DEFAULT_MESSAGE_EDIT_WINDOW_SECONDS,
    reply_to: ReplyQuote | None = None,
    reply_to_author: ChatProfile | None = None,
    thread: ThreadSummary | None = None,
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
                reply_to=present_reply_to(reply_to, reply_to_author),
                thread=thread,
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
    # SPEC-030 (R3): as mencoes do texto novo; ausente, as mencoes saem. Sem `null`.
    mentions: MentionList | None = None

    @field_validator("mentions", mode="before")
    @classmethod
    def _mentions_not_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("mentions nao aceita null.")
        return value

    @property
    def link_preview_id_sent(self) -> bool:
        return "linkPreviewId" in self.model_fields_set


def present_attachment(attachment: Attachment) -> dict[str, Any]:
    """`MessageAttachment` (SPEC-029): sem URL nem `fileId`; `name` so no documento e
    `durationSeconds` so no audio."""

    body: dict[str, Any] = {
        "id": attachment.id,
        "type": attachment.type.value,
        "status": attachment.status.value,
        "contentType": attachment.content_type,
        "sizeBytes": attachment.size_bytes,
    }
    if attachment.name is not None:
        body["name"] = attachment.name
    if attachment.duration_seconds is not None:
        body["durationSeconds"] = attachment.duration_seconds
    return body
