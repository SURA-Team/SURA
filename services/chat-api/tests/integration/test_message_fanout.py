"""Distribuicao com duas instancias do chat-api sobre o mesmo banco (SPEC-024, T031;
cenarios 1.1 e 1.4, FR-001 e FR-009; pesquisa R2 e R5).

O evento vai a todas as conexoes abertas dos participantes vigentes, nas duas instancias,
inclusive as outras conexoes do autor, com `clientMessageId` so nas do autor. Nao vai a
conexao vencida nem a quem nao participa, e a conexao que falha no envio sai do registro.
Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Iterator
from datetime import timedelta

import pytest
from chat_app import ChatTestApp, FakeStructure, FakeUsers, build_chat_app, token
from chat_database import postgres_url, requires_postgres
from chat_realtime import (
    connect,
    create_group,
    now,
    receive_json_within,
    wait_listening,
)
from fake_websocket import FakeWebSocket
from sqlalchemy import Engine

from chat_api.application.ports.realtime import RealtimeConnection

pytestmark = requires_postgres


@pytest.fixture
def two_instances(clean_engine: Engine) -> Iterator[tuple[ChatTestApp, ChatTestApp]]:
    users, structure = FakeUsers(), FakeStructure()
    for user_id in ("u-1", "u-2", "u-3"):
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


def _send(app: ChatTestApp, conversation_id: str, user_id: str, client_id: str) -> dict:
    response = app.client.post(
        f"/api/v1/chat/conversations/{conversation_id}/messages",
        json={"clientMessageId": client_id, "body": "Check-in confirmado"},
        headers=token(user_id),
    )
    assert response.status_code == 201
    return response.json()["data"]


def _ping_is_next(websocket) -> None:  # type: ignore[no-untyped-def]
    """Nada chegou antes do `pong`: a conexao nao recebeu o evento."""

    websocket.send_json({"action": "ping"})
    assert receive_json_within(websocket) == {"type": "pong"}


def test_evento_chega_as_duas_instancias_com_client_id_so_para_o_autor(
    two_instances: tuple[ChatTestApp, ChatTestApp], clean_engine: Engine
) -> None:
    a, b = two_instances
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    client_id = str(uuid.uuid4())

    with (
        connect(a, "u-1") as author_on_a,
        connect(b, "u-1", session_id="sessao-2") as author_on_b,
        connect(b, "u-2") as member_on_b,
        connect(a, "u-3") as outsider_on_a,
    ):
        sent = _send(a, conversation_id, "u-1", client_id)

        events = [receive_json_within(ws) for ws in (author_on_a, author_on_b, member_on_b)]
        for event in events:
            assert event["type"] == "message.created"
            assert event["data"]["message"]["id"] == sent["id"]
            assert event["data"]["message"]["seq"] == sent["seq"]
        assert events[0]["data"]["message"]["clientMessageId"] == client_id
        assert events[1]["data"]["message"]["clientMessageId"] == client_id
        assert "clientMessageId" not in events[2]["data"]["message"]
        # A instancia A ja entregou ao autor; quem nao participa nao recebeu nada.
        _ping_is_next(outsider_on_a)


def test_conexao_vencida_recebe_o_fechamento_e_nao_a_mensagem(
    two_instances: tuple[ChatTestApp, ChatTestApp], clean_engine: Engine
) -> None:
    a, _ = two_instances
    conversation_id = create_group(clean_engine, "u-1", "u-2")

    # O `exp` do JWT e um segundo inteiro: com 2 s, o token vale de 1 a 2 s, o bastante para
    # pedir o ticket e abrir a conexao; com 1 s, podia vencer antes do pedido do ticket.
    with connect(a, "u-2", expires_in_seconds=2) as expiring, connect(a, "u-2") as current:
        time.sleep(2.2)
        _send(a, conversation_id, "u-1", str(uuid.uuid4()))

        closing = receive_json_within(expiring)
        assert closing["type"] == "connection.closing"
        assert closing["data"] == {"reason": "expired"}
        assert receive_json_within(current)["type"] == "message.created"


def test_conexao_que_falha_no_envio_sai_do_registro(
    two_instances: tuple[ChatTestApp, ChatTestApp], clean_engine: Engine
) -> None:
    a, _ = two_instances
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    failing = FakeWebSocket(fail=True)
    connection = RealtimeConnection(
        connection_id=str(uuid.uuid4()),
        user_id="u-2",
        session_id="sessao-1",
        expires_at=now() + timedelta(minutes=15),
        socket=failing,
    )
    a.client.portal.call(a.realtime.registry.register, connection)  # type: ignore[union-attr]

    with connect(a, "u-2") as healthy:
        _send(a, conversation_id, "u-1", str(uuid.uuid4()))
        assert receive_json_within(healthy)["type"] == "message.created"

    assert failing.closed_with == 1011
    assert not a.realtime.registry.is_registered(connection)
