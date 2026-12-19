"""Informacoes da mensagem (SPEC-025, `getMessageInfo`; pesquisa R8, decisao D5).

- T036 (cenario 2.1): o autor ve cada participante com entrega, leitura e hora, na ordem
  da pesquisa R8, e quem ainda nao recebeu aparece sem `deliveredAt` (DEC-085 q2: a lista
  devolve todos os participantes do envio, e a secao "Ainda nao recebeu" e do aplicativo);
- T037 (cenario 2.2): um participante le, o autor recebe `receipt.updated` com o
  `recipientId` dele, e `getMessageInfo` em seguida mostra a leitura;
- T038 (cenario 2.3, FR-007): quem nao e o autor recebe 409, sem a lista, e nunca recebe
  `receipt.updated` de mensagem de outro;
- T040 (cenario 2.5): quem entrou no grupo depois da mensagem nao aparece;
- T041 (SC-003): grupo de 50 participantes com p95 abaixo de 500 ms.

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import time
from datetime import datetime

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_realtime import connect
from chat_receipts import (
    join,
    list_messages,
    mark_read,
    message_info,
    next_event,
    open_conversation,
    ping_is_next,
    send_rest,
)
from contract_schemas import assert_asyncapi_schema, assert_openapi_schema
from sqlalchemy import Engine

from chat_api.domain.conversation import ConversationType

pytestmark = requires_postgres


def _info(app: ChatTestApp, conversation_id: str, message_id: str, user_id: str = "u-1") -> dict:
    response = message_info(app, conversation_id, message_id, user_id)
    assert response.status_code == 200, response.text
    assert_openapi_schema(response.json(), "MessageInfoEnvelope")
    return response.json()["data"]


def _at(value: str) -> datetime:
    return datetime.fromisoformat(value)


# --- T036 -------------------------------------------------------------------------------


def test_cenario_2_1_cada_participante_com_entrega_leitura_e_hora_na_ordem(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-1", "u-2", "u-3", "u-4", "u-5"):
        chat_app.users.put(user_id, name=f"Pessoa {user_id}")
    chat_app.users.put("u-6", name="Alice")
    conversation_id = open_conversation(
        clean_engine, ConversationType.GROUP, "u-1", "u-2", "u-3", "u-4", "u-5", "u-6"
    )
    message = send_rest(chat_app, conversation_id, "u-1")

    mark_read(chat_app, conversation_id, "u-2", message["seq"])
    mark_read(chat_app, conversation_id, "u-3", message["seq"])
    list_messages(chat_app, conversation_id, "u-4")  # entrega implicita, sem leitura

    data = _info(chat_app, conversation_id, message["id"])

    # Lidos, da leitura mais recente; entregues; por fim os sem entrega, por nome.
    assert [r["profile"]["id"] for r in data["recipients"]] == [
        "u-3",
        "u-2",
        "u-4",
        "u-6",
        "u-5",
    ]
    by_id = {r["profile"]["id"]: r for r in data["recipients"]}
    assert by_id["u-2"]["profile"]["name"] == "Pessoa u-2"
    assert _at(by_id["u-3"]["readAt"]) >= _at(by_id["u-2"]["readAt"])
    assert {"deliveredAt", "readAt"} <= set(by_id["u-2"])
    assert "deliveredAt" in by_id["u-4"] and "readAt" not in by_id["u-4"]
    # Quem ainda nao recebeu vem na lista, sem `deliveredAt` (DEC-085 q2).
    for user_id in ("u-5", "u-6"):
        assert set(by_id[user_id]) == {"profile"}
    assert data["deliveryStatus"] == "sent"
    # O autor nunca aparece na propria lista.
    assert "u-1" not in by_id


# --- T037 -------------------------------------------------------------------------------


def test_cenario_2_2_leitura_de_um_participante_atualiza_a_informacao(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-1", "u-2", "u-3"):
        realtime_app.users.put(user_id)
    conversation_id = open_conversation(
        clean_engine, ConversationType.GROUP, "u-1", "u-2", "u-3"
    )

    with connect(realtime_app, "u-1") as author:
        message = send_rest(realtime_app, conversation_id, "u-1")
        next_event(author, "message.created")
        before = _info(realtime_app, conversation_id, message["id"])
        assert all("readAt" not in r for r in before["recipients"])

        mark_read(realtime_app, conversation_id, "u-2", message["seq"])

        event = next_event(author, "receipt.updated")
        assert_asyncapi_schema(event, "ReceiptUpdatedEvent")
        assert event["data"]["recipientId"] == "u-2"
        [item] = event["data"]["items"]

    after = _info(realtime_app, conversation_id, message["id"])
    reader = next(r for r in after["recipients"] if r["profile"]["id"] == "u-2")
    assert reader["readAt"] == item["readAt"]
    assert after["recipients"][0]["profile"]["id"] == "u-2"


# --- T038 -------------------------------------------------------------------------------


def test_cenario_2_3_so_o_autor_ve_quem_leu(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-1", "u-2", "u-3"):
        realtime_app.users.put(user_id)
    conversation_id = open_conversation(
        clean_engine, ConversationType.GROUP, "u-1", "u-2", "u-3"
    )

    with connect(realtime_app, "u-2") as other, connect(realtime_app, "u-3") as reader:
        message = send_rest(realtime_app, conversation_id, "u-1")
        next_event(other, "message.created")
        next_event(reader, "message.created")
        mark_read(realtime_app, conversation_id, "u-3", message["seq"])

        for user_id in ("u-2", "u-3"):
            response = message_info(realtime_app, conversation_id, message["id"], user_id)
            assert response.status_code == 409
            assert response.json()["error"]["code"] == "CONVERSATION_ACTION_NOT_ALLOWED"
            assert "recipients" not in response.text
        # Nem quem leu nem o outro participante recebem o recibo da mensagem de `u-1`.
        ping_is_next(other)
        # SPEC-028: quem leu recebe o contador novo (`notificationState.updated`).
        next_event(reader, "notificationState.updated")
        ping_is_next(reader)


# --- T040 -------------------------------------------------------------------------------


def test_cenario_2_5_quem_entrou_depois_nao_aparece(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-1", "u-2", "u-3"):
        chat_app.users.put(user_id)
    conversation_id = open_conversation(clean_engine, ConversationType.GROUP, "u-1", "u-2")
    message = send_rest(chat_app, conversation_id, "u-1")
    join(clean_engine, conversation_id, "u-3")
    later = send_rest(chat_app, conversation_id, "u-1", "depois")

    assert [r["profile"]["id"] for r in _info(chat_app, conversation_id, message["id"])[
        "recipients"
    ]] == ["u-2"]
    assert {
        r["profile"]["id"] for r in _info(chat_app, conversation_id, later["id"])["recipients"]
    } == {"u-2", "u-3"}


# --- T041 -------------------------------------------------------------------------------


def test_sc_003_grupo_de_50_responde_com_p95_abaixo_de_500_ms(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    members = [f"u-{index}" for index in range(2, 51)]
    for user_id in ("u-1", *members):
        chat_app.users.put(user_id)
    conversation_id = open_conversation(clean_engine, ConversationType.GROUP, "u-1", *members)
    message = send_rest(chat_app, conversation_id, "u-1")
    for user_id in members[:25]:
        mark_read(chat_app, conversation_id, user_id, message["seq"])

    durations = []
    for _ in range(20):
        started = time.perf_counter()
        data = _info(chat_app, conversation_id, message["id"])
        durations.append(time.perf_counter() - started)
    assert len(data["recipients"]) == 49

    durations.sort()
    p95 = durations[int(len(durations) * 0.95) - 1]
    assert p95 < 0.5, f"p95 de {p95 * 1000:.0f} ms"
