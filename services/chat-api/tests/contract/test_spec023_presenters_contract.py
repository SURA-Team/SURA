"""Formato das respostas da SPEC-023 contra o Contrato OpenAPI de Chat, sem banco (T070).

Monta `ConversationRequest`, o `viewer` com os campos novos e o `ChatProfile` com
`contactRestricted` pelos apresentadores da API e confere com o validador dos testes de
contrato. Os testes de contrato com o banco conferem as mesmas respostas de ponta a ponta.
"""

from __future__ import annotations

from datetime import UTC, datetime

from contract_schemas import assert_openapi_schema

from chat_api.api.schemas.conversations import (
    present_conversation,
    present_conversation_request,
    present_profile,
)
from chat_api.application.conversation_queries import ConversationView
from chat_api.application.conversation_request_queries import ConversationRequestView
from chat_api.application.profile_resolver import ChatProfile
from chat_api.domain.conversation import (
    ConversationShape,
    ConversationType,
    ParticipantRole,
    ViewerContext,
    build_viewer,
)
from chat_api.domain.conversation_request import RequestStatus
from chat_api.domain.restricted_profile import ChatPermissionFlags

AT = datetime(2026, 12, 13, 12, tzinfo=UTC)
SENDER = ChatProfile(id="u-1", name="Ana Souza", status="inactive")


def test_conversation_request() -> None:
    for status in (RequestStatus.PENDING, RequestStatus.ARCHIVED):
        body = present_conversation_request(
            ConversationRequestView(
                conversation_id="c-1",
                status=status,
                sender=SENDER,
                requested_at=AT,
                last_activity_at=AT,
                excerpt="x" * 120,
            )
        )
        assert_openapi_schema(body, "ConversationRequest")


def test_viewer_com_os_campos_novos() -> None:
    shape = ConversationShape(ConversationType.DIRECT, direct_key="u-1:u-2")
    contexts = [
        ViewerContext(
            role=ParticipantRole.MEMBER,
            participant_can_publish=False,
            has_general_channel_publish=False,
            has_channels_manage=False,
            counterpart_permissions=ChatPermissionFlags(True, False),
            request_status=RequestStatus.PENDING,
        ),
        ViewerContext(
            role=ParticipantRole.MEMBER,
            participant_can_publish=False,
            has_general_channel_publish=False,
            has_channels_manage=False,
            viewer_permissions=ChatPermissionFlags(True, False),
        ),
    ]
    for context in contexts:
        body = present_conversation(
            ConversationView(
                id="c-1",
                type=ConversationType.DIRECT,
                read_only=False,
                last_activity_at=AT,
                viewer=build_viewer(shape, context),
                counterpart=SENDER,
            )
        )
        assert_openapi_schema(body, "ConversationSummary")
        assert_openapi_schema(body["viewer"], "ConversationViewer")


def test_chat_profile_com_contact_restricted() -> None:
    profile = ChatProfile(id="u-2", name="Rita", status="active", contact_restricted=True)
    assert_openapi_schema(present_profile(profile), "ChatProfile")
