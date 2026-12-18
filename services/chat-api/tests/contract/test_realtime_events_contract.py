"""Eventos do Contrato WebSocket do Chat (SPEC-024, T028).

Cada `message.created` e `connection.closing` que o registro de conexoes envia ao socket
falso e conferido contra os esquemas do contrato, com o `$ref` de `message.created` ao
esquema `Message` do Contrato OpenAPI de Chat resolvido.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from chat_realtime import run_async
from contract_schemas import assert_asyncapi_payload, assert_asyncapi_schema
from fake_websocket import FakeWebSocket

from chat_api.api.schemas.messages import (
    connection_closing_event,
    message_created_event,
    pong_event,
)
from chat_api.application.ports.realtime import RealtimeConnection
from chat_api.application.profile_resolver import ChatProfile, NamedRef
from chat_api.domain.message import Message
from chat_api.domain.realtime import CloseReason
from chat_api.infrastructure.realtime.connection_registry import (
    InMemoryConnectionRegistry,
)

NOW = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)
AUTHOR = ChatProfile(
    id="u-1",
    name="Ana Souza",
    status="active",
    photo_url="https://arquivos.local/foto-1?assinatura=x",
    job_title=NamedRef("job-1", "Recepcionista"),
    property=NamedRef("prop-1", "Hotel Centro"),
)
MESSAGE = Message(
    id=str(uuid.uuid4()),
    conversation_id=str(uuid.uuid4()),
    seq=42,
    author_user_id="u-1",
    client_message_id=str(uuid.uuid4()),
    body="Check-in do grupo das 14h confirmado. 👍\nAté já",
    created_at=NOW,
)


def _registry() -> InMemoryConnectionRegistry:
    return InMemoryConnectionRegistry(
        concurrency=50, timeout_seconds=2, closing_event=connection_closing_event
    )


def _connection(user_id: str, socket: FakeWebSocket, expires_at: datetime) -> RealtimeConnection:
    return RealtimeConnection(
        connection_id=str(uuid.uuid4()),
        user_id=user_id,
        session_id="sessao-1",
        expires_at=expires_at,
        socket=socket,
    )


def test_message_created_valida_com_e_sem_client_message_id() -> None:
    registry = _registry()
    author_socket, other_socket = FakeWebSocket(), FakeWebSocket()
    author = _connection("u-1", author_socket, NOW + timedelta(minutes=15))
    other = _connection("u-2", other_socket, NOW + timedelta(minutes=15))

    result = run_async(
        registry.deliver(
            [
                (author, message_created_event(MESSAGE, AUTHOR, True)),
                (other, message_created_event(MESSAGE, AUTHOR, False)),
            ]
        )
    )

    assert (result.delivered, result.failed) == (2, 0)
    [for_author] = author_socket.events("message.created")
    [for_other] = other_socket.events("message.created")
    for event in (for_author, for_other):
        assert_asyncapi_schema(event, "MessageCreatedEvent")
        assert event["data"]["message"]["body"] == MESSAGE.body
        assert event["data"]["message"]["seq"] == 42
        # SPEC-031: `kind` em todos.
        assert event["data"]["message"]["kind"] == "text"
    assert for_author["data"]["message"]["clientMessageId"] == MESSAGE.client_message_id
    assert "clientMessageId" not in for_other["data"]["message"]
    # SPEC-031: `editableUntil` so ao autor.
    assert for_author["data"]["message"]["editableUntil"] == "2026-12-08T12:15:00Z"
    assert "editableUntil" not in for_other["data"]["message"]


def test_connection_closing_valida_nos_dois_motivos() -> None:
    registry = _registry()
    inactivated, expired = FakeWebSocket(), FakeWebSocket()
    registry.register(_connection("u-1", inactivated, NOW + timedelta(minutes=15)))
    registry.register(_connection("u-2", expired, NOW - timedelta(seconds=1)))

    closed_user = run_async(registry.close_user("u-1", CloseReason.USER_INACTIVATED.value))
    closed_expired = run_async(registry.close_expired(NOW))

    assert (closed_user, closed_expired) == (1, 1)
    for socket, reason in ((inactivated, "userInactivated"), (expired, "expired")):
        [event] = socket.events("connection.closing")
        assert_asyncapi_schema(event, "ConnectionClosingEvent")
        assert event["data"] == {"reason": reason}
        assert socket.closed_with == 1000
    assert registry.count() == 0


def test_pong_valida() -> None:
    assert_asyncapi_payload(pong_event(), "pong")
    assert_asyncapi_payload({"action": "ping"}, "ping")


# SPEC-034 (T022): `conversation.pinnedMessagesUpdated`, como a distribuicao o envia.


def test_pinned_messages_updated_valida_com_e_sem_prazo_e_vazio() -> None:
    from chat_api.api.schemas.saved_messages import pinned_messages_event
    from chat_api.application.pinned_message_service import PinnedMessageView
    from chat_api.application.ports.repositories import PinnedMessageRecord
    from chat_api.domain.saved_messages import PinDuration

    def view(duration: PinDuration, expires_at: datetime | None) -> PinnedMessageView:
        record = PinnedMessageRecord(
            message=MESSAGE,
            duration=duration,
            pinned_at=NOW,
            expires_at=expires_at,
            pinned_by_user_id="u-2",
        )
        return PinnedMessageView(record=record, author=AUTHOR)

    registry = _registry()
    socket = FakeWebSocket()
    connection = _connection("u-2", socket, NOW + timedelta(minutes=15))
    events = [
        pinned_messages_event(
            MESSAGE.conversation_id,
            [view(PinDuration.ONE_DAY, NOW + timedelta(hours=24)), view(PinDuration.ALWAYS, None)],
        ),
        pinned_messages_event(MESSAGE.conversation_id, []),
    ]

    result = run_async(registry.deliver([(connection, event) for event in events]))

    assert (result.delivered, result.failed) == (2, 0)
    received = socket.events("conversation.pinnedMessagesUpdated")
    assert len(received) == 2
    for event in received:
        assert_asyncapi_schema(event, "PinnedMessagesUpdatedEvent")
        assert event["data"]["conversationId"] == MESSAGE.conversation_id
    with_pins, empty = received
    assert [pin["duration"] for pin in with_pins["data"]["pinnedMessages"]] == ["oneDay", "always"]
    assert "expiresAt" not in with_pins["data"]["pinnedMessages"][1]
    assert "clientMessageId" not in with_pins["data"]["pinnedMessages"][0]["message"]
    assert empty["data"]["pinnedMessages"] == []


def test_message_created_com_a_previa_de_link_valida() -> None:
    """SPEC-032, T039 (cenario 2.1): o evento leva `linkPreview` pelo esquema `Message`."""

    from chat_api.domain.link_preview import AttachedLinkPreview

    registry = _registry()
    socket = FakeWebSocket()
    connection = _connection("u-2", socket, NOW + timedelta(minutes=15))
    preview = AttachedLinkPreview(
        id=str(uuid.uuid4()),
        url="https://exemplo.com.br/escala",
        title="Escala da semana",
        description=None,
        site_name="Exemplo",
        has_image=False,
    )

    run_async(registry.deliver([(connection, message_created_event(MESSAGE, AUTHOR, False, preview))]))

    [event] = socket.events("message.created")
    assert_asyncapi_schema(event, "MessageCreatedEvent")
    assert event["data"]["message"]["linkPreview"] == {
        "id": preview.id,
        "url": "https://exemplo.com.br/escala",
        "title": "Escala da semana",
        "siteName": "Exemplo",
        "hasImage": False,
    }


# --- SPEC-025 (T018): `confirmDelivery` e `receipt.updated` ------------------------------


def _receipt_items(count: int) -> list:
    from chat_api.application.receipt_fanout import ReceiptItem
    from chat_api.domain.receipts import DeliveryStatus

    return [
        ReceiptItem(
            message_id=str(uuid.uuid4()),
            seq=index + 1,
            delivery_status=DeliveryStatus.READ if index % 2 else DeliveryStatus.DELIVERED,
            delivered_at=NOW,
            read_at=NOW + timedelta(seconds=5) if index % 2 else None,
        )
        for index in range(count)
    ]


def test_confirm_delivery_valida_e_campo_a_mais_nao() -> None:
    import pytest

    assert_asyncapi_payload(
        {"action": "confirmDelivery", "messageId": str(uuid.uuid4())}, "confirmDelivery"
    )
    with pytest.raises(AssertionError):
        assert_asyncapi_payload({"action": "confirmDelivery"}, "confirmDelivery")
    with pytest.raises(AssertionError):
        assert_asyncapi_payload(
            {"action": "confirmDelivery", "messageId": "m-1", "seq": 3}, "confirmDelivery"
        )


def test_receipt_updated_valida_com_e_sem_read_at_ate_100_itens() -> None:
    from chat_api.api.schemas.messages import receipt_updated_event

    registry = _registry()
    socket = FakeWebSocket()
    connection = _connection("u-1", socket, NOW + timedelta(minutes=15))
    items = _receipt_items(100)

    run_async(registry.deliver([(connection, receipt_updated_event("conv-1", "u-2", items))]))

    [event] = socket.events("receipt.updated")
    assert_asyncapi_schema(event, "ReceiptUpdatedEvent")
    data = event["data"]
    assert (data["conversationId"], data["recipientId"], len(data["items"])) == (
        "conv-1",
        "u-2",
        100,
    )
    first, second = data["items"][:2]
    assert first == {
        "messageId": items[0].message_id,
        "seq": 1,
        "deliveryStatus": "delivered",
        "deliveredAt": "2026-12-08T12:00:00Z",
    }
    assert second["readAt"] == "2026-12-08T12:00:05Z"
    assert second["deliveryStatus"] == "read"


def test_receipt_updated_com_mais_de_100_itens_nao_valida() -> None:
    import pytest

    from chat_api.api.schemas.messages import receipt_updated_event

    with pytest.raises(AssertionError):
        assert_asyncapi_schema(
            receipt_updated_event("conv-1", "u-2", _receipt_items(101)), "ReceiptUpdatedEvent"
        )


def test_message_created_ao_autor_com_delivery_status_valida() -> None:
    from chat_api.domain.receipts import DeliveryStatus

    for_author = message_created_event(MESSAGE, AUTHOR, True, delivery_status=DeliveryStatus.SENT)
    for_other = message_created_event(MESSAGE, AUTHOR, False, delivery_status=DeliveryStatus.SENT)

    assert_asyncapi_schema(for_author, "MessageCreatedEvent")
    assert for_author["data"]["message"]["deliveryStatus"] == "sent"
    # FR-007: so o autor ve o status.
    assert "deliveryStatus" not in for_other["data"]["message"]
