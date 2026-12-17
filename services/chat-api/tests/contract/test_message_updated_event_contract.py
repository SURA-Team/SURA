"""Evento `message.updated` contra o Contrato WebSocket do Chat (SPEC-031, T017; pesquisa R6).

Cada `message.updated` que o registro envia ao socket falso, da mensagem editada e da
excluida, com e sem os campos do autor, e conferido contra `MessageUpdatedEvent`, com o
`$ref` ao esquema `Message` do Contrato OpenAPI de Chat resolvido.
"""

from __future__ import annotations

import uuid
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from chat_realtime import run_async
from contract_schemas import assert_asyncapi_schema
from fake_websocket import FakeWebSocket

from chat_api.api.schemas.messages import (
    connection_closing_event,
    message_updated_event,
)
from chat_api.application.ports.realtime import RealtimeConnection
from chat_api.application.profile_resolver import ChatProfile, NamedRef
from chat_api.domain.message import DeletionReason, Message
from chat_api.infrastructure.realtime.connection_registry import (
    InMemoryConnectionRegistry,
)

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
AUTHOR = ChatProfile(
    id="u-1",
    name="Ana Souza",
    status="active",
    photo_url="https://arquivos.local/foto-1?assinatura=x",
    job_title=NamedRef("job-1", "Recepcionista"),
    property=NamedRef("prop-1", "Hotel Centro"),
)
SENT = Message(
    id=str(uuid.uuid4()),
    conversation_id=str(uuid.uuid4()),
    seq=42,
    author_user_id="u-1",
    client_message_id=str(uuid.uuid4()),
    body="Texto novo do check-in",
    created_at=NOW,
)
EDITED = replace(SENT, edited_at=NOW + timedelta(minutes=4))
DELETED = replace(
    EDITED,
    deleted_at=NOW + timedelta(minutes=6),
    deleted_by_user_id="u-1",
    deletion_reason=DeletionReason.AUTHOR,
)
REMOVED = replace(
    SENT,
    deleted_at=NOW + timedelta(days=2),
    deleted_by_user_id="u-dono",
    deletion_reason=DeletionReason.MODERATION,
)


def _connection(user_id: str, socket: FakeWebSocket) -> RealtimeConnection:
    return RealtimeConnection(
        connection_id=str(uuid.uuid4()),
        user_id=user_id,
        session_id="sessao-1",
        expires_at=NOW + timedelta(minutes=15),
        socket=socket,
    )


def _deliver(message: Message) -> tuple[dict, dict]:
    registry = InMemoryConnectionRegistry(
        concurrency=50, timeout_seconds=2, closing_event=connection_closing_event
    )
    author_socket, other_socket = FakeWebSocket(), FakeWebSocket()
    result = run_async(
        registry.deliver(
            [
                (_connection("u-1", author_socket), message_updated_event(message, AUTHOR, True)),
                (_connection("u-2", other_socket), message_updated_event(message, AUTHOR, False)),
            ]
        )
    )
    assert (result.delivered, result.failed) == (2, 0)
    [for_author] = author_socket.events("message.updated")
    [for_other] = other_socket.events("message.updated")
    for event in (for_author, for_other):
        assert_asyncapi_schema(event, "MessageUpdatedEvent")
    return for_author["data"]["message"], for_other["data"]["message"]


def test_editada_valida_com_e_sem_os_campos_do_autor() -> None:
    for_author, for_other = _deliver(EDITED)

    for message in (for_author, for_other):
        assert message["body"] == EDITED.body
        assert message["editedAt"] == "2026-12-10T12:04:00Z"
        assert message["kind"] == "text"
        assert "deletion" not in message
    assert for_author["clientMessageId"] == EDITED.client_message_id
    assert for_author["editableUntil"] == "2026-12-10T12:15:00Z"
    assert "clientMessageId" not in for_other
    assert "editableUntil" not in for_other


@pytest.mark.parametrize(
    ("message", "by"), [(DELETED, "author"), (REMOVED, "moderation")], ids=["apagada", "removida"]
)
def test_excluida_valida_so_com_o_aviso(message: Message, by: str) -> None:
    for_author, for_other = _deliver(message)

    for data in (for_author, for_other):
        assert data["deletion"]["by"] == by
        for absent in ("body", "editedAt", "editableUntil"):
            assert absent not in data
        assert "Texto novo" not in repr(data)
        assert "u-dono" not in repr(data)
    assert for_author["clientMessageId"] == message.client_message_id
    assert "clientMessageId" not in for_other
