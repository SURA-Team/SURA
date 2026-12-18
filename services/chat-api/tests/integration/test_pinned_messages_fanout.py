"""Aviso `pinnedMessages` e o evento `conversation.pinnedMessagesUpdated` (SPEC-034, T022;
cenarios 1.1 e 1.5; pesquisa R5).

- O aviso vai na transacao: chega as escutas so depois do commit e nunca chega se ela for
  desfeita (o 409 do limite).
- Desafixar o que nao esta fixado nao envia nada.
- A distribuicao chega aos participantes vigentes conectados, nas duas instancias, com a
  lista filtrada por destinatario, e nao vai a quem nao participa. O evento e conferido
  contra o Contrato WebSocket do Chat.

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from chat_app import ChatTestApp, FakeStructure, FakeUsers, build_chat_app, token
from chat_database import postgres_url, requires_postgres
from chat_pins import MANAGE, pin, send, unpin
from chat_realtime import (
    connect,
    create_group,
    receive_json_within,
    unit_of_work,
    wait_listening,
)
from contract_schemas import assert_asyncapi_schema
from sqlalchemy import Engine

from chat_api.domain.saved_messages import PinDuration

pytestmark = requires_postgres

EVENT = "conversation.pinnedMessagesUpdated"


@pytest.fixture
def two_instances(clean_engine: Engine) -> Iterator[tuple[ChatTestApp, ChatTestApp]]:
    users, structure = FakeUsers(), FakeStructure()
    for user_id in ("dono", "u-2", "u-3", "u-fora"):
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


def _ping_is_next(websocket) -> None:  # type: ignore[no-untyped-def]
    """Nada chegou antes do `pong`: a conexao nao recebeu evento."""

    websocket.send_json({"action": "ping"})
    assert receive_json_within(websocket) == {"type": "pong"}


def test_cenario_1_1_evento_chega_aos_participantes_das_duas_instancias(
    two_instances: tuple[ChatTestApp, ChatTestApp], clean_engine: Engine
) -> None:
    a, b = two_instances
    group_id = create_group(clean_engine, "dono", "u-2", "u-3")
    message_id = send(a, group_id, "u-2")["id"]

    with (
        connect(a, "dono") as owner_on_a,
        connect(b, "u-2") as member_on_b,
        connect(b, "u-fora") as outsider_on_b,
    ):
        assert pin(a, group_id, message_id, "dono", duration="always").status_code == 200

        events = [receive_json_within(ws) for ws in (owner_on_a, member_on_b)]
        for event in events:
            assert event["type"] == EVENT
            assert_asyncapi_schema(event, "PinnedMessagesUpdatedEvent")
            assert event["data"]["conversationId"] == group_id
            [item] = event["data"]["pinnedMessages"]
            assert item["message"]["id"] == message_id and item["duration"] == "always"
        _ping_is_next(outsider_on_b)


def test_cenario_1_5_desafixar_avisa_so_com_mudanca(
    two_instances: tuple[ChatTestApp, ChatTestApp], clean_engine: Engine
) -> None:
    a, _ = two_instances
    group_id = create_group(clean_engine, "dono", "u-2")
    message_id = send(a, group_id, "u-2")["id"]
    assert pin(a, group_id, message_id, "dono").status_code == 200

    with connect(a, "u-2") as member:
        assert unpin(a, group_id, message_id, "dono").status_code == 204
        event = receive_json_within(member)
        assert event["type"] == EVENT
        assert event["data"]["pinnedMessages"] == []

        # De novo, sem fixacao: 204 e nenhum evento.
        assert unpin(a, group_id, message_id, "dono").status_code == 204
        _ping_is_next(member)


def test_recusa_nao_envia_aviso(
    two_instances: tuple[ChatTestApp, ChatTestApp], clean_engine: Engine
) -> None:
    a, _ = two_instances
    group_id = create_group(clean_engine, "dono", "u-2")
    ids = [send(a, group_id, "u-2")["id"] for _ in range(4)]
    for message_id in ids[:3]:
        assert pin(a, group_id, message_id, "dono").status_code == 200

    with connect(a, "u-2") as member:
        assert pin(a, group_id, ids[3], "dono").status_code == 409
        assert pin(a, group_id, ids[3], "u-2").status_code == 409
        assert pin(a, group_id, ids[3], "u-2", MANAGE).status_code == 409
        _ping_is_next(member)


def test_aviso_so_chega_depois_do_commit(
    two_instances: tuple[ChatTestApp, ChatTestApp], clean_engine: Engine
) -> None:
    a, _ = two_instances
    group_id = create_group(clean_engine, "dono", "u-2")
    message_id = send(a, group_id, "u-2")["id"]

    with connect(a, "u-2") as member:
        # Transacao desfeita: o aviso enviado nela nunca chega.
        with pytest.raises(RuntimeError), unit_of_work(clean_engine)() as repos:
            repos.notifier.notify_pinned_messages(group_id, "correlacao-desfeita")
            raise RuntimeError("desfaz")
        _ping_is_next(member)

        with unit_of_work(clean_engine)() as repos:
            repos.pinned_messages.save(group_id, message_id, "dono", PinDuration.ALWAYS)
            repos.notifier.notify_pinned_messages(group_id, "correlacao-confirmada")
            # Antes do commit, nada chegou.
            _ping_is_next(member)

        event = receive_json_within(member)
        assert event["type"] == EVENT
        assert [p["message"]["id"] for p in event["data"]["pinnedMessages"]] == [message_id]


def test_quem_saiu_nao_recebe_o_evento(
    two_instances: tuple[ChatTestApp, ChatTestApp], clean_engine: Engine
) -> None:
    """Quem saiu do grupo nao recebe mais o evento das fixadas."""

    a, _ = two_instances
    group_id = a.client.post(
        "/api/v1/chat/groups",
        json={"name": "Turno", "participantIds": ["u-2", "u-3"]},
        headers=token("dono"),
    ).json()["data"]["id"]
    message_id = send(a, group_id, "u-2")["id"]
    left = a.client.post(f"/api/v1/chat/conversations/{group_id}/leave", headers=token("u-3"))
    assert left.status_code == 204

    with connect(a, "u-3") as former, connect(a, "u-2") as member:
        assert pin(a, group_id, message_id, "dono").status_code == 200
        assert receive_json_within(member)["type"] == EVENT
        _ping_is_next(former)
