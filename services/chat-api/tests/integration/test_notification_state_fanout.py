"""Silenciar e tirar o silêncio avisam todos os aparelhos da pessoa (SPEC-028, T018;
cenário 3.7; FR-008; pesquisa R3; decisão D3).

O aviso `notificationState` sai na transação do silêncio e vira
`notificationState.updated` só nas conexões de quem silenciou, nesta instância e na
outra. Tirar o silêncio que não valia não avisa. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from chat_app import ChatTestApp, FakeStructure, FakeUsers, build_chat_app
from chat_database import postgres_url, requires_postgres
from chat_notifications import mute, send, unmute
from chat_realtime import connect, create_group, wait_listening
from chat_receipts import next_event, ping_is_next
from contract_schemas import assert_asyncapi_schema
from sqlalchemy import Engine

pytestmark = requires_postgres


@pytest.fixture
def two_instances(clean_engine: Engine) -> Iterator[tuple[ChatTestApp, ChatTestApp]]:
    users, structure = FakeUsers(), FakeStructure()
    for user_id in ("u-1", "u-2"):
        users.put(user_id)
    apps = [
        build_chat_app(
            clean_engine,
            realtime=True,
            database_url=postgres_url(),
            users=users,
            structure=structure,
        )
        for _ in range(2)
    ]
    with apps[0].client, apps[1].client:
        for instance in apps:
            wait_listening(instance)
        yield apps[0], apps[1]


def test_cenario_3_7_silenciar_num_aparelho_avisa_os_dois(
    two_instances: tuple[ChatTestApp, ChatTestApp], clean_engine: Engine
) -> None:
    first, second = two_instances
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    send(first, conversation_id, "u-2")
    send(first, conversation_id, "u-2")

    with (
        connect(first, "u-1", session_id="celular") as phone,
        connect(second, "u-1", session_id="tablet") as tablet,
        connect(first, "u-2") as other,
    ):
        response = mute(first, conversation_id, "u-1", "eightHours")
        assert response.status_code == 200

        for websocket in (phone, tablet):
            event = next_event(websocket, "notificationState.updated")
            assert_asyncapi_schema(event, "NotificationStateUpdatedEvent")
            assert event["data"] == {
                "conversationId": conversation_id,
                "unreadCount": 2,
                "lastReadSeq": 0,
                "mute": response.json()["data"],
                "unreadTotal": 0,
            }

        assert unmute(second, conversation_id, "u-1").status_code == 204

        for websocket in (phone, tablet):
            event = next_event(websocket, "notificationState.updated")
            assert "mute" not in event["data"]
            assert event["data"]["unreadTotal"] == 2
        ping_is_next(other)


def test_tirar_silencio_que_nao_valia_nao_avisa(
    two_instances: tuple[ChatTestApp, ChatTestApp], clean_engine: Engine
) -> None:
    first, _ = two_instances
    conversation_id = create_group(clean_engine, "u-1", "u-2")

    with connect(first, "u-1") as websocket:
        assert unmute(first, conversation_id, "u-1").status_code == 204

        ping_is_next(websocket)
