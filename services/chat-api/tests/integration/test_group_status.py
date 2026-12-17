"""Status resumido no grupo (SPEC-025; data-model, "Status resumido"; pesquisa R5 e R10).

- T039 (cenario 2.4, FR-008, caso de borda de quem saiu): o resumo e `read` so com todos
  os participantes do envio que continuam lidos, e `delivered` quando todos receberam; quem
  saiu antes de ler aparece com `leftAt` e deixa de contar (DEC-053 q1);
- T052 (DEC-085 q1): `readCount` (X) e `recipientsCount` (Y) de "Lida por X de Y". Y conta
  so os participantes do envio que continuam no grupo, X os que deles leram; ausentes na
  conversa 1 pra 1 e para quem nao e o autor, na API e em `receipt.updated`.

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_realtime import connect
from chat_receipts import (
    join,
    leave,
    list_messages,
    mark_read,
    message_info,
    next_event,
    open_conversation,
    send_rest,
)
from contract_schemas import assert_asyncapi_schema, assert_openapi_schema
from sqlalchemy import Engine

from chat_api.domain.conversation import ConversationType

pytestmark = requires_postgres


def _own(app: ChatTestApp, conversation_id: str, message_id: str) -> dict:
    [item] = [m for m in list_messages(app, conversation_id, "u-1") if m["id"] == message_id]
    assert_openapi_schema(item, "Message")
    return item


def _summary(app: ChatTestApp, conversation_id: str, message_id: str) -> tuple:
    item = _own(app, conversation_id, message_id)
    return item["deliveryStatus"], item.get("readCount"), item.get("recipientsCount")


def _group(app: ChatTestApp, engine: Engine) -> str:
    for user_id in ("u-1", "u-2", "u-3", "u-4", "u-5"):
        app.users.put(user_id)
    return open_conversation(engine, ConversationType.GROUP, "u-1", "u-2", "u-3", "u-4")


# --- T039 -------------------------------------------------------------------------------


def test_cenario_2_4_lida_so_quando_todos_que_continuam_leram(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _group(chat_app, clean_engine)
    message = send_rest(chat_app, conversation_id, "u-1")
    assert _summary(chat_app, conversation_id, message["id"]) == ("sent", 0, 3)

    mark_read(chat_app, conversation_id, "u-2", message["seq"])
    mark_read(chat_app, conversation_id, "u-3", message["seq"])
    assert _summary(chat_app, conversation_id, message["id"]) == ("sent", 2, 3)

    # `u-4` recebe: todos receberam, dois leram.
    list_messages(chat_app, conversation_id, "u-4")
    assert _summary(chat_app, conversation_id, message["id"]) == ("delivered", 2, 3)

    # `u-4` sai antes de ler: deixa de contar, e os que continuam ja leram (DEC-053 q1).
    leave(clean_engine, conversation_id, "u-4")
    assert _summary(chat_app, conversation_id, message["id"]) == ("read", 2, 2)

    response = message_info(chat_app, conversation_id, message["id"], "u-1")
    data = response.json()["data"]
    assert data["deliveryStatus"] == "read"
    by_id = {r["profile"]["id"]: r for r in data["recipients"]}
    assert "leftAt" in by_id["u-4"] and "readAt" not in by_id["u-4"]
    assert all("leftAt" not in by_id[u] for u in ("u-2", "u-3"))


def test_quem_saiu_e_voltou_conta_como_quem_saiu(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _group(chat_app, clean_engine)
    message = send_rest(chat_app, conversation_id, "u-1")
    for user_id in ("u-2", "u-3"):
        mark_read(chat_app, conversation_id, user_id, message["seq"])

    leave(clean_engine, conversation_id, "u-4")
    join(clean_engine, conversation_id, "u-4")

    # O periodo novo comeca depois da mensagem e nao a ve (decisao D7).
    assert _summary(chat_app, conversation_id, message["id"]) == ("read", 2, 2)
    data = message_info(chat_app, conversation_id, message["id"], "u-1").json()["data"]
    [returning] = [r for r in data["recipients"] if r["profile"]["id"] == "u-4"]
    assert "leftAt" in returning


# --- T052 -------------------------------------------------------------------------------


def test_contagens_y_so_com_quem_continua_e_x_com_quem_leu(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _group(chat_app, clean_engine)
    sent = send_rest(chat_app, conversation_id, "u-1")
    # O envio ja traz o "Lida por 0 de Y" no grupo.
    assert (sent["deliveryStatus"], sent["readCount"], sent["recipientsCount"]) == (
        "sent",
        0,
        3,
    )

    mark_read(chat_app, conversation_id, "u-2", sent["seq"])
    join(clean_engine, conversation_id, "u-5")  # entrou depois: nao conta
    leave(clean_engine, conversation_id, "u-3")  # saiu sem ler: deixa de contar

    assert _summary(chat_app, conversation_id, sent["id"]) == ("sent", 1, 2)


def test_contagens_ausentes_na_conversa_1_pra_1_e_para_quem_nao_e_o_autor(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _group(chat_app, clean_engine)
    direct_id = open_conversation(clean_engine, ConversationType.DIRECT, "u-1", "u-2")
    in_group = send_rest(chat_app, conversation_id, "u-1")
    in_direct = send_rest(chat_app, direct_id, "u-1")
    mark_read(chat_app, direct_id, "u-2", in_direct["seq"])

    assert "readCount" not in in_direct and "recipientsCount" not in in_direct
    assert _summary(chat_app, direct_id, in_direct["id"]) == ("read", None, None)

    [seen_by_other] = list_messages(chat_app, conversation_id, "u-2")
    assert seen_by_other["id"] == in_group["id"]
    assert not {"deliveryStatus", "readCount", "recipientsCount"} & set(seen_by_other)


def test_contagens_no_recibo_em_tempo_real(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _group(realtime_app, clean_engine)
    direct_id = open_conversation(clean_engine, ConversationType.DIRECT, "u-1", "u-2")

    with connect(realtime_app, "u-1") as author:
        in_group = send_rest(realtime_app, conversation_id, "u-1")
        next_event(author, "message.created")
        mark_read(realtime_app, conversation_id, "u-2", in_group["seq"])

        event = next_event(author, "receipt.updated")
        assert_asyncapi_schema(event, "ReceiptUpdatedEvent")
        [item] = event["data"]["items"]
        assert (item["deliveryStatus"], item["readCount"], item["recipientsCount"]) == (
            "sent",
            1,
            3,
        )

        in_direct = send_rest(realtime_app, direct_id, "u-1")
        next_event(author, "message.created")
        mark_read(realtime_app, direct_id, "u-2", in_direct["seq"])

        [item] = next_event(author, "receipt.updated")["data"]["items"]
        assert item["deliveryStatus"] == "read"
        assert "readCount" not in item and "recipientsCount" not in item
