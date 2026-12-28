"""Recibo entre duas instancias do chat-api sobre o mesmo banco (SPEC-025, T022; cenario
1.3; pesquisa R7).

B confirma a entrega numa instancia e depois le pela outra; A, conectado so na primeira,
recebe os dois `receipt.updated` pelo aviso `receipts` do `LISTEN`/`NOTIFY`. A instancia
sem conexao do autor nao entrega nada. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from chat_app import ChatTestApp, FakeStructure, FakeUsers, build_chat_app
from chat_database import postgres_url, requires_postgres
from chat_realtime import connect, wait_listening
from chat_receipts import (
    confirm,
    mark_read,
    next_event,
    open_conversation,
    ping_is_next,
    send_rest,
)
from contract_schemas import assert_asyncapi_schema
from sqlalchemy import Engine

from chat_api.domain.conversation import ConversationType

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
        for app in apps:
            wait_listening(app)
        yield apps[0], apps[1]


def test_cenario_1_3_recibo_atravessa_as_instancias(
    two_instances: tuple[ChatTestApp, ChatTestApp], clean_engine: Engine
) -> None:
    first, second = two_instances
    conversation_id = open_conversation(clean_engine, ConversationType.DIRECT, "u-1", "u-2")

    with connect(first, "u-1") as author, connect(second, "u-2") as recipient:
        message = send_rest(first, conversation_id, "u-1")
        next_event(author, "message.created")
        next_event(recipient, "message.created")

        confirm(recipient, message["id"])
        delivered = next_event(author, "receipt.updated")
        assert_asyncapi_schema(delivered, "ReceiptUpdatedEvent")
        assert delivered["data"]["items"][0]["deliveryStatus"] == "delivered"

        mark_read(second, conversation_id, "u-2", message["seq"])
        read = next_event(author, "receipt.updated")
        assert read["data"]["items"][0]["deliveryStatus"] == "read"

        # A instancia de B nao tem conexao do autor: B nao recebe nenhum recibo.
        # SPEC-028: quem leu recebe o contador novo (`notificationState.updated`).
        next_event(recipient, "notificationState.updated")
        ping_is_next(recipient)
        ping_is_next(author)
