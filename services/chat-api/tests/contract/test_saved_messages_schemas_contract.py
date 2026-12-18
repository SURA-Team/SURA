"""Esquemas da SPEC-034 contra os contratos de Chat (T011), sem banco.

As saidas montadas pelo `api/schemas/saved_messages.py` validam contra o Contrato OpenAPI
de Chat e o evento contra o Contrato WebSocket do Chat; as entradas sao estritas (ADR-011).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from contract_schemas import assert_asyncapi_schema, assert_openapi_schema
from pydantic import ValidationError

from chat_api.api.schemas.saved_messages import (
    MessageCategoryInput,
    PinMessageInput,
    SavedMessagesQuery,
    SetMessageCategoriesInput,
    pinned_messages_updated_event,
    present_category,
    present_category_list,
    present_pinned_message,
    present_saved_message,
    present_saved_page,
    present_viewer_marks,
)
from chat_api.application.conversation_queries import ConversationView, PropertyView
from chat_api.application.message_service import MessageView
from chat_api.application.ports.repositories import (
    MessageCategoryRecord,
    PinnedMessageRecord,
)
from chat_api.application.profile_resolver import ChatProfile
from chat_api.domain.conversation import (
    ChannelKind,
    ConversationType,
    ConversationViewer,
    ParticipantRole,
)
from chat_api.domain.message import Message
from chat_api.domain.saved_messages import CategoryRef, PinDuration, ViewerMarks

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
AUTHOR = ChatProfile(id="user-2", name="Carlos Pereira", status="active")
MESSAGE = Message(
    id=str(uuid.uuid4()),
    conversation_id=str(uuid.uuid4()),
    seq=42,
    author_user_id="user-2",
    client_message_id=str(uuid.uuid4()),
    body="Check-in do grupo da excursão às 15h.",
    created_at=NOW,
)
MARKS = ViewerMarks(favorite=True, categories=(CategoryRef("cat-1", "Hóspedes VIP"),))
CATEGORY = MessageCategoryRecord(
    id=str(uuid.uuid4()), name="Hóspedes VIP", messages_count=8, created_at=NOW
)


def _pinned(duration: PinDuration, expires_at: datetime | None) -> PinnedMessageRecord:
    return PinnedMessageRecord(
        message=MESSAGE,
        duration=duration,
        pinned_at=NOW,
        expires_at=expires_at,
        pinned_by_user_id="user-1",
    )


def _conversation(**fields) -> ConversationView:
    viewer = ConversationViewer(
        role=ParticipantRole.MEMBER,
        can_publish=True,
        can_manage_participants=False,
        can_leave=True,
        can_moderate_messages=False,
    )
    return ConversationView(
        id=MESSAGE.conversation_id,
        read_only=False,
        last_activity_at=NOW,
        viewer=viewer,
        **fields,
    )


def test_fixada_com_e_sem_prazo_valida_e_vem_sem_campos_do_autor() -> None:
    with_expiry = present_pinned_message(
        _pinned(PinDuration.SEVEN_DAYS, NOW + timedelta(days=7)), AUTHOR
    )
    always = present_pinned_message(_pinned(PinDuration.ALWAYS, None), AUTHOR)

    assert_openapi_schema(with_expiry, "PinnedMessage")
    assert_openapi_schema(always, "PinnedMessage")
    assert with_expiry["expiresAt"] == "2026-12-17T12:00:00Z"
    assert "expiresAt" not in always
    for body in (with_expiry, always):
        assert "clientMessageId" not in body["message"]
        assert "viewerMarks" not in body["message"]


def test_marcacoes_e_categorias_validam() -> None:
    assert_openapi_schema(present_viewer_marks(MARKS), "MessageViewerMarks")
    assert_openapi_schema(present_viewer_marks(ViewerMarks()), "MessageViewerMarks")
    assert_openapi_schema(present_category(CATEGORY), "MessageCategory")
    assert present_category_list([CATEGORY])["maxCategories"] == 20


@pytest.mark.parametrize(
    "fields",
    [
        {"type": ConversationType.GROUP, "name": "Recepção — Turno da noite"},
        {"type": ConversationType.DIRECT, "counterpart": AUTHOR},
        {
            "type": ConversationType.CHANNEL,
            "channel_kind": ChannelKind.PROPERTY,
            "property": PropertyView("prop-1", "Hotel Centro", "active"),
        },
        {"type": ConversationType.CHANNEL, "channel_kind": ChannelKind.GENERAL},
    ],
)
def test_mensagem_salva_e_pagina_validam(fields) -> None:
    saved = present_saved_message(
        MessageView(MESSAGE, AUTHOR, False), MARKS, _conversation(**fields)
    )

    assert_openapi_schema(saved, "SavedMessage")
    assert saved["message"]["viewerMarks"]["favorite"] is True
    # O `jsonschema` nao entende o `nullable: true` do OpenAPI 3.0: a pagina e conferida
    # com um cursor, e o `null` da ultima pagina, a parte.
    assert_openapi_schema(
        {"success": True, "data": present_saved_page([saved], "c-1", 2)}, "SavedMessagePage"
    )
    assert present_saved_page([saved], None, 1)["nextCursor"] is None


def test_evento_de_fixadas_valida_vazio_e_preenchido() -> None:
    pinned = present_pinned_message(_pinned(PinDuration.ONE_DAY, NOW + timedelta(hours=24)), AUTHOR)

    assert_asyncapi_schema(
        pinned_messages_updated_event(MESSAGE.conversation_id, [pinned]),
        "PinnedMessagesUpdatedEvent",
    )
    assert_asyncapi_schema(
        pinned_messages_updated_event(MESSAGE.conversation_id, []),
        "PinnedMessagesUpdatedEvent",
    )


def test_entradas_aceitam_o_formato_do_contrato() -> None:
    assert PinMessageInput.model_validate({"duration": "sevenDays"}).duration is (
        PinDuration.SEVEN_DAYS
    )
    assert MessageCategoryInput.model_validate({"name": "a" * 40}).name == "a" * 40
    ids = [f"cat-{index}" for index in range(20)]
    assert SetMessageCategoriesInput.model_validate({"categoryIds": ids}).categoryIds == ids
    assert SetMessageCategoriesInput.model_validate({"categoryIds": []}).categoryIds == []
    query = SavedMessagesQuery.model_validate({})
    assert (query.cursor, query.limit) == (None, 30)


@pytest.mark.parametrize(
    ("model", "payload"),
    [
        (PinMessageInput, {"duration": "forever"}),
        (PinMessageInput, {}),
        (PinMessageInput, {"duration": "always", "extra": 1}),
        (MessageCategoryInput, {"name": ""}),
        (MessageCategoryInput, {"name": "a" * 41}),
        (MessageCategoryInput, {"name": "VIP", "color": "red"}),
        (SetMessageCategoriesInput, {"categoryIds": ["cat-1", "cat-1"]}),
        (SetMessageCategoriesInput, {"categoryIds": [f"cat-{i}" for i in range(21)]}),
        (SetMessageCategoriesInput, {"categoryIds": [""]}),
        (SetMessageCategoriesInput, {}),
        (SavedMessagesQuery, {"limit": 101}),
        (SavedMessagesQuery, {"limit": 0}),
        (SavedMessagesQuery, {"page": 1}),
    ],
)
def test_entradas_fora_do_contrato_sao_recusadas(model, payload) -> None:
    with pytest.raises(ValidationError):
        model.model_validate(payload)
