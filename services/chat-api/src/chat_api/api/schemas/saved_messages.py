"""Entradas e saidas das mensagens fixadas e salvas, em camelCase (ADR-010) - SPEC-034.

Formatos do Contrato OpenAPI de Chat (`PinMessageInput`, `MessageCategoryInput`,
`SetMessageCategoriesInput`, `PinnedMessage`, `MessageViewerMarks`, `MessageCategory`,
`SavedMessage` e `SavedMessagePage`) e do Contrato WebSocket do Chat
(`conversation.pinnedMessagesUpdated`). As entradas sao estritas (ADR-011): campo
desconhecido e recusado com HTTP 400.

`viewerMarks` so vai nas respostas REST feitas a propria pessoa (pesquisa da SPEC-034,
R7): nunca nas fixadas nem nos eventos.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Annotated, Any

from pydantic import Field, StringConstraints, field_validator

from chat_api.api.schemas.conversations import present_profile
from chat_api.api.schemas.messages import present_message
from chat_api.api.validation import StrictModel
from chat_api.application.conversation_queries import ConversationView
from chat_api.application.message_service import MessageView
from chat_api.application.pinned_message_service import PinnedMessageView
from chat_api.application.ports.repositories import (
    MessageCategoryRecord,
    PinnedMessageRecord,
)
from chat_api.application.profile_resolver import ChatProfile
from chat_api.application.saved_message_service import (
    SavedConversationView,
    SavedMessagePageView,
)
from chat_api.application.viewer_marks import MarkedMessageView
from chat_api.domain.saved_messages import (
    MAX_CATEGORIES_PER_USER,
    MAX_CATEGORY_NAME_LENGTH,
    PinDuration,
    ViewerMarks,
)

PINNED_MESSAGES_UPDATED = "conversation.pinnedMessagesUpdated"
DEFAULT_SAVED_PAGE_LIMIT = 30
MAX_SAVED_PAGE_LIMIT = 100

IdentifierStr = Annotated[str, StringConstraints(min_length=1, max_length=64)]


class PinMessageInput(StrictModel):
    """`PinMessageInput`: por quanto tempo a mensagem fica fixada (DEC-018 q3)."""

    duration: PinDuration


class MessageCategoryInput(StrictModel):
    """`MessageCategoryInput`. Espacos das pontas e caracteres de controle ficam no
    dominio (`normalize_category_name`)."""

    name: Annotated[str, StringConstraints(min_length=1, max_length=MAX_CATEGORY_NAME_LENGTH)]


class SetMessageCategoriesInput(StrictModel):
    """`SetMessageCategoriesInput`: todas as categorias da mensagem; vazia tira de todas."""

    categoryIds: Annotated[list[IdentifierStr], Field(max_length=MAX_CATEGORIES_PER_USER)]

    @field_validator("categoryIds")
    @classmethod
    def _unique(cls, values: list[str]) -> list[str]:
        if len(set(values)) != len(values):
            raise ValueError("Identificadores repetidos.")
        return values


class SavedMessagesQuery(StrictModel):
    """Cursor e `limit` de `listFavoriteMessages` e `listCategoryMessages`."""

    cursor: Annotated[str, StringConstraints(min_length=1, max_length=512)] | None = None
    limit: int = Field(default=DEFAULT_SAVED_PAGE_LIMIT, ge=1, le=MAX_SAVED_PAGE_LIMIT)


def present_pinned_message(record: PinnedMessageRecord, author: ChatProfile) -> dict[str, Any]:
    """`PinnedMessage`: a mensagem sem os campos so do autor e sem `viewerMarks`."""

    body: dict[str, Any] = {
        "message": present_message(MessageView(record.message, author, False)),
        "duration": record.duration.value,
        "pinnedAt": _datetime(record.pinned_at),
    }
    if record.expires_at is not None:
        body["expiresAt"] = _datetime(record.expires_at)
    return body


def present_pinned_messages(views: Sequence[PinnedMessageView]) -> list[dict[str, Any]]:
    """`Conversation.pinnedMessages` e os itens de `pinMessage`, na ordem recebida."""

    return [present_pinned_message(view.record, view.author) for view in views]


def present_viewer_marks(marks: ViewerMarks) -> dict[str, Any]:
    return {
        "favorite": marks.favorite,
        "categories": [{"id": ref.id, "name": ref.name} for ref in marks.categories],
    }


def present_category(record: MessageCategoryRecord) -> dict[str, Any]:
    return {
        "id": record.id,
        "name": record.name,
        "messagesCount": record.messages_count,
        "createdAt": _datetime(record.created_at),
    }


def present_category_list(records: Sequence[MessageCategoryRecord]) -> dict[str, Any]:
    """Dados de `listMessageCategories`, com `maxCategories` para o "4 de 20"."""

    return {
        "items": [present_category(record) for record in records],
        "maxCategories": MAX_CATEGORIES_PER_USER,
    }


def present_saved_conversation(view: ConversationView | SavedConversationView) -> dict[str, Any]:
    """`SavedMessageConversation`: os campos de `ConversationSummary` que dizem de onde a
    mensagem veio."""

    body: dict[str, Any] = {"id": view.id, "type": view.type.value}
    if view.channel_kind is not None:
        body["channelKind"] = view.channel_kind.value
    if view.name is not None:
        body["name"] = view.name
    if view.counterpart is not None:
        body["counterpart"] = present_profile(view.counterpart)
    if view.property is not None:
        prop: dict[str, Any] = {"id": view.property.id}
        if view.property.name is not None:
            prop["name"] = view.property.name
        if view.property.status is not None:
            prop["status"] = view.property.status
        body["property"] = prop
    return body


def present_saved_message(
    message: MessageView,
    marks: ViewerMarks,
    conversation: ConversationView | SavedConversationView,
) -> dict[str, Any]:
    """`SavedMessage`: a mensagem sempre com `viewerMarks` e a conversa dela."""

    return {
        "message": {**present_message(message), "viewerMarks": present_viewer_marks(marks)},
        "conversation": present_saved_conversation(conversation),
    }


def present_saved_page(
    items: Sequence[dict[str, Any]], next_cursor: str | None, total_count: int
) -> dict[str, Any]:
    """Dados de `SavedMessagePage`."""

    return {"items": list(items), "nextCursor": next_cursor, "totalCount": total_count}


def present_saved_message_page(page: SavedMessagePageView) -> dict[str, Any]:
    """Dados de `listFavoriteMessages` (e, na historia 3, de `listCategoryMessages`)."""

    return present_saved_page(
        [present_saved_message(item.message, item.marks, item.conversation) for item in page.items],
        page.next_cursor,
        page.total_count,
    )


def present_listed_message(view: MessageView) -> dict[str, Any]:
    """`Message` de `listConversationMessages`: `present_message` sem mudanca e, por cima,
    o `viewerMarks` da pessoa, quando a pagina o trouxe (T045)."""

    body = present_message(view)
    if isinstance(view, MarkedMessageView):
        body["viewerMarks"] = present_viewer_marks(view.viewer_marks)
    return body


def pinned_messages_updated_event(
    conversation_id: str, pinned_messages: Sequence[dict[str, Any]]
) -> dict[str, Any]:
    """`conversation.pinnedMessagesUpdated`, com as fixadas que o destinatario pode ler."""

    return {
        "type": PINNED_MESSAGES_UPDATED,
        "eventId": str(uuid.uuid4()),
        "occurredAt": _datetime(datetime.now(UTC)),
        "data": {"conversationId": conversation_id, "pinnedMessages": list(pinned_messages)},
    }


def _datetime(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def pinned_messages_event(
    conversation_id: str, views: Sequence[PinnedMessageView]
) -> dict[str, Any]:
    """O evento de um destinatario, com as fixadas que ele le (distribuicao, T028)."""

    return pinned_messages_updated_event(conversation_id, present_pinned_messages(views))
