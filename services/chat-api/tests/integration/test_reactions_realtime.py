"""Evento `message.reactionsUpdated` de ponta a ponta (SPEC-030, T016 e T018; pesquisa R2;
plano, N2; SC-001).

- O aviso vai na transacao da reacao e chega as duas instancias depois do commit.
- Chega aos participantes que leem a mensagem, inclusive as outras conexoes de quem
  reagiu; nao vai a quem nao participa nem a quem entrou depois da mensagem.
- Repetir o mesmo emoji e retirar sem reacao nao enviam nada.
- O evento confere com o Contrato WebSocket do Chat.
- SC-001: o tempo entre a resposta do `PUT` e a chegada a tres conexoes fica com p95
  abaixo de 500 ms (meta do plano; a spec pede ate 2 s).

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import statistics
import time
from collections.abc import Iterator

import pytest
from chat_app import ChatTestApp, FakeStructure, FakeUsers, build_chat_app
from chat_database import postgres_url, requires_postgres
from chat_pins import send
from chat_reactions import HEART, THUMBS, react, unreact
from chat_realtime import (
    add_member,
    connect,
    create_group,
    receive_json_within,
    wait_listening,
)
from contract_schemas import assert_asyncapi_schema
from sqlalchemy import Engine

pytestmark = requires_postgres

EVENT = "message.reactionsUpdated"
SAMPLES = 20
P95_LIMIT_SECONDS = 0.5


@pytest.fixture
def two_instances(clean_engine: Engine) -> Iterator[tuple[ChatTestApp, ChatTestApp]]:
    users, structure = FakeUsers(), FakeStructure()
    for user_id in ("dono", "u-2", "u-3", "u-fora", "novo"):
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


def _next_reactions_event(websocket) -> dict:  # type: ignore[no-untyped-def, type-arg]
    while True:
        event = receive_json_within(websocket)
        if event["type"] == EVENT:
            return event


def test_cenario_1_1_evento_chega_aos_que_leem_nas_duas_instancias(
    two_instances: tuple[ChatTestApp, ChatTestApp], clean_engine: Engine
) -> None:
    a, b = two_instances
    group_id = create_group(clean_engine, "dono", "u-2", "u-3")
    message_id = send(a, group_id, "dono")["id"]
    add_member(clean_engine, group_id, "novo")

    with (
        connect(a, "dono") as owner_on_a,
        connect(b, "u-2") as reactor_on_b,
        connect(a, "u-2") as reactor_on_a,
        connect(b, "u-fora") as outsider,
        connect(b, "novo") as joined_later,
    ):
        assert react(a, group_id, message_id, "u-2", THUMBS).status_code == 200

        for websocket in (owner_on_a, reactor_on_b, reactor_on_a):
            event = _next_reactions_event(websocket)
            assert_asyncapi_schema(event, "MessageReactionsUpdatedEvent")
            assert event["data"] == {
                "conversationId": group_id,
                "messageId": message_id,
                "reactions": [{"emoji": THUMBS, "count": 1}],
                "actor": {"userId": "u-2", "emoji": THUMBS},
            }
        _ping_is_next(outsider)
        _ping_is_next(joined_later)


def test_troca_e_retirada_chegam_em_ordem_e_repeticao_nao_envia(
    two_instances: tuple[ChatTestApp, ChatTestApp], clean_engine: Engine
) -> None:
    a, b = two_instances
    group_id = create_group(clean_engine, "dono", "u-2")
    message_id = send(a, group_id, "dono")["id"]

    with connect(b, "dono") as owner:
        react(a, group_id, message_id, "u-2", THUMBS)
        react(a, group_id, message_id, "u-2", THUMBS)  # repeticao: sem evento
        react(a, group_id, message_id, "u-2", HEART)
        unreact(a, group_id, message_id, "u-2")
        unreact(a, group_id, message_id, "u-2")  # sem reacao: sem evento

        received = [_next_reactions_event(owner)["data"] for _ in range(3)]
        assert [(d["reactions"], d["actor"]["emoji"]) for d in received] == [
            ([{"emoji": THUMBS, "count": 1}], THUMBS),
            ([{"emoji": HEART, "count": 1}], HEART),
            ([], None),
        ]
        _ping_is_next(owner)


def test_sc_001_p95_abaixo_de_500_ms_ate_tres_conexoes(
    two_instances: tuple[ChatTestApp, ChatTestApp], clean_engine: Engine
) -> None:
    a, b = two_instances
    group_id = create_group(clean_engine, "dono", "u-2", "u-3")
    message_id = send(a, group_id, "dono")["id"]
    emojis = (THUMBS, HEART)
    delays: list[float] = []

    with connect(a, "dono") as c1, connect(b, "u-2") as c2, connect(b, "u-3") as c3:
        for n in range(SAMPLES):
            assert react(a, group_id, message_id, "u-3", emojis[n % 2]).status_code == 200
            answered = time.perf_counter()
            for websocket in (c1, c2, c3):
                _next_reactions_event(websocket)
            delays.append(time.perf_counter() - answered)

    p95 = statistics.quantiles(delays, n=20)[-1]
    assert p95 < P95_LIMIT_SECONDS, f"p95 de {p95 * 1000:.0f} ms"
