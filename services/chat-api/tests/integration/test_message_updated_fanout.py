"""Distribuicao do aviso `messageUpdated` com o banco e a escuta de verdade (SPEC-031, T018;
pesquisa R6; FR-007; DEC-017 q3).

A edicao e a exclusao (T037 e T057) ainda nao existem nesta fase: o teste grava o aviso com
`notify_message_updated` numa transacao propria, como o caso de uso fara. Confere que:

- o aviso so chega depois do commit, e nunca se a transacao for desfeita;
- quem entrou na conversa depois do envio nao recebe;
- as outras conexoes de quem mudou recebem;
- o autor recebe `editableUntil` e `clientMessageId`, e os demais nao.

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_realtime import add_member, connect, create_group, receive_json_within
from contract_schemas import assert_asyncapi_schema
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from chat_api.infrastructure.realtime.postgres_notifier import PostgresRealtimeNotifier

pytestmark = requires_postgres


def _send(app: ChatTestApp, conversation_id: str, user_id: str) -> dict:
    response = app.client.post(
        f"/api/v1/chat/conversations/{conversation_id}/messages",
        json={"clientMessageId": str(uuid.uuid4()), "body": "Check-in confirmado"},
        headers=token(user_id),
    )
    assert response.status_code == 201
    return response.json()["data"]


def _ping_is_next(websocket) -> None:  # type: ignore[no-untyped-def]
    """Nada chegou antes do `pong`: a conexao nao recebeu o evento."""

    websocket.send_json({"action": "ping"})
    assert receive_json_within(websocket) == {"type": "pong"}


def _skip_created(*websockets) -> None:  # type: ignore[no-untyped-def]
    for websocket in websockets:
        assert receive_json_within(websocket)["type"] == "message.created"


def test_aviso_so_chega_depois_do_commit(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    realtime_app.users.put("u-1")

    with connect(realtime_app, "u-2") as member:
        sent = _send(realtime_app, conversation_id, "u-1")
        _skip_created(member)

        with Session(clean_engine) as session:
            PostgresRealtimeNotifier(session).notify_message_updated(
                conversation_id, sent["id"], "corr-desfeita"
            )
            session.rollback()
        _ping_is_next(member)

        with Session(clean_engine) as session:
            PostgresRealtimeNotifier(session).notify_message_updated(
                conversation_id, sent["id"], "corr-1"
            )
            # Antes do commit, nada.
            _ping_is_next(member)
            session.commit()

        event = receive_json_within(member)
        assert event["type"] == "message.updated"
        assert event["data"]["message"]["id"] == sent["id"]
        assert_asyncapi_schema(event, "MessageUpdatedEvent")


def test_destinatarios_pelo_envio_e_campos_do_autor(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    for user_id in ("u-1", "u-2", "u-3"):
        realtime_app.users.put(user_id)

    with (
        connect(realtime_app, "u-1") as author_a,
        connect(realtime_app, "u-1", session_id="sessao-2") as author_b,
        connect(realtime_app, "u-2") as member,
        connect(realtime_app, "u-3") as late,
    ):
        sent = _send(realtime_app, conversation_id, "u-1")
        _skip_created(author_a, author_b, member)
        # `u-3` entra depois do envio: nao ve a mensagem (DEC-017 q3).
        add_member(clean_engine, conversation_id, "u-3")

        with Session(clean_engine) as session:
            PostgresRealtimeNotifier(session).notify_message_updated(
                conversation_id, sent["id"], "corr-2"
            )
            session.commit()

        for_author = [receive_json_within(ws) for ws in (author_a, author_b)]
        for_member = receive_json_within(member)
        for event in (*for_author, for_member):
            assert event["type"] == "message.updated"
            assert_asyncapi_schema(event, "MessageUpdatedEvent")
            assert event["data"]["message"]["kind"] == "text"
        for event in for_author:
            assert event["data"]["message"]["clientMessageId"] == sent["clientMessageId"]
            assert event["data"]["message"]["editableUntil"] == sent["editableUntil"]
        assert "clientMessageId" not in for_member["data"]["message"]
        assert "editableUntil" not in for_member["data"]["message"]
        _ping_is_next(late)
