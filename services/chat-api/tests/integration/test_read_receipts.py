"""Leitura das mensagens (SPEC-025; pesquisa R3).

- T020 (cenario 1.3, FR-006, FR-007): `markConversationRead` de B passa a mensagem a
  `read`, e A recebe o evento em tempo real; o envio de B tambem le o que estava acima; o
  evento nao vai a B nem as conexoes de outros participantes.
- T021 (cenario 1.5): um `markConversationRead` passa todas de uma vez, num so evento por
  autor com ate 100 itens, e em varios acima disso.
- T023 (casos de borda): a leitura num aparelho conta para o colaborador mesmo com outro
  aparelho sem a mensagem; as mensagens antigas de quem foi inativado mantem o ultimo
  status.
- T064 (caso de borda, SPEC-031): a mensagem apagada pelo autor ou removida pela
  moderacao nao tem `deliveryStatus`, `getMessageInfo` dela responde 404
  `MESSAGE_NOT_FOUND`, e a leitura dela nao manda recibo ao autor.

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_realtime import connect
from chat_receipts import (
    list_messages,
    mark_read,
    next_event,
    open_conversation,
    ping_is_next,
    receipts_of,
    send,
    send_rest,
)
from contract_schemas import assert_asyncapi_schema
from sqlalchemy import Engine

from chat_api.domain.conversation import ConversationType

pytestmark = requires_postgres


def _users(app: ChatTestApp, *user_ids: str) -> None:
    for user_id in user_ids:
        app.users.put(user_id)


# --- T020 -------------------------------------------------------------------------------


def test_cenario_1_3_leitura_chega_ao_autor_sem_atualizar(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    _users(realtime_app, "u-1", "u-2")
    conversation_id = open_conversation(clean_engine, ConversationType.DIRECT, "u-1", "u-2")

    with connect(realtime_app, "u-1") as author, connect(realtime_app, "u-2") as reader:
        message = send_rest(realtime_app, conversation_id, "u-1")
        next_event(author, "message.created")
        next_event(reader, "message.created")

        mark_read(realtime_app, conversation_id, "u-2", message["seq"])

        event = next_event(author, "receipt.updated")
        assert_asyncapi_schema(event, "ReceiptUpdatedEvent")
        assert event["data"]["recipientId"] == "u-2"
        [item] = event["data"]["items"]
        assert (item["messageId"], item["deliveryStatus"]) == (message["id"], "read")
        # Sem confirmacao antes, a entrega ganha a mesma hora da leitura (pesquisa R3).
        assert item["deliveredAt"] == item["readAt"]
        # Quem leu nao recebe o recibo (FR-007); recebe so o contador novo (SPEC-028).
        assert next_event(reader, "notificationState.updated")["data"]["unreadCount"] == 0
        ping_is_next(reader)

    [own] = list_messages(realtime_app, conversation_id, "u-1")
    assert own["deliveryStatus"] == "read"


def test_cenario_1_3_envio_de_quem_responde_le_o_que_estava_acima(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    _users(realtime_app, "u-1", "u-2")
    conversation_id = open_conversation(clean_engine, ConversationType.DIRECT, "u-1", "u-2")

    with connect(realtime_app, "u-1") as author:
        first = send_rest(realtime_app, conversation_id, "u-1")
        next_event(author, "message.created")

        reply = send_rest(realtime_app, conversation_id, "u-2", "respondendo")

        # O `message.created` da resposta vem antes do recibo (fila da conversa, D15).
        assert next_event(author, "message.created")["data"]["message"]["id"] == reply["id"]
        [item] = next_event(author, "receipt.updated")["data"]["items"]
        assert (item["messageId"], item["deliveryStatus"]) == (first["id"], "read")
        ping_is_next(author)

    # A propria resposta nao ganha recibo de quem a escreveu.
    assert set(receipts_of(clean_engine, conversation_id, "u-2")) == {first["seq"]}


def test_recibo_nao_vai_aos_outros_participantes(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    _users(realtime_app, "u-1", "u-2", "u-3")
    conversation_id = open_conversation(
        clean_engine, ConversationType.GROUP, "u-1", "u-2", "u-3"
    )

    with (
        connect(realtime_app, "u-1") as author,
        connect(realtime_app, "u-2") as reader,
        connect(realtime_app, "u-3") as other,
    ):
        message = send_rest(realtime_app, conversation_id, "u-1")
        for websocket in (author, reader, other):
            next_event(websocket, "message.created")

        mark_read(realtime_app, conversation_id, "u-2", message["seq"])

        [item] = next_event(author, "receipt.updated")["data"]["items"]
        # No grupo, `read` so quando todos leram (FR-008): `u-3` ainda nao recebeu.
        assert item["deliveryStatus"] == "sent"
        assert "readAt" in item
        # SPEC-028: quem leu recebe o contador novo (`notificationState.updated`).
        next_event(reader, "notificationState.updated")
        ping_is_next(reader)
        ping_is_next(other)


# --- T021 -------------------------------------------------------------------------------


def test_cenario_1_5_varias_nao_lidas_num_so_evento(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    _users(realtime_app, "u-1", "u-2")
    conversation_id = open_conversation(clean_engine, ConversationType.DIRECT, "u-1", "u-2")
    messages = [send(clean_engine, conversation_id, "u-1", f"m{i}") for i in range(3)]

    with connect(realtime_app, "u-1") as author:
        mark_read(realtime_app, conversation_id, "u-2", messages[-1].seq)

        event = next_event(author, "receipt.updated")
        assert [i["seq"] for i in event["data"]["items"]] == [1, 2, 3]
        assert {i["deliveryStatus"] for i in event["data"]["items"]} == {"read"}
        ping_is_next(author)

    stored = receipts_of(clean_engine, conversation_id, "u-2")
    # Todas de uma vez, numa instrucao so: a mesma hora de leitura.
    assert len({row.read_at for row in stored.values()}) == 1


def test_cenario_1_5_acima_de_100_vira_varios_eventos(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    _users(realtime_app, "u-1", "u-2")
    conversation_id = open_conversation(clean_engine, ConversationType.DIRECT, "u-1", "u-2")
    for index in range(150):
        send(clean_engine, conversation_id, "u-1", f"m{index}")

    with connect(realtime_app, "u-1") as author:
        mark_read(realtime_app, conversation_id, "u-2", 150)

        events = [next_event(author, "receipt.updated") for _ in range(2)]
        for event in events:
            assert_asyncapi_schema(event, "ReceiptUpdatedEvent")
        assert [len(e["data"]["items"]) for e in events] == [100, 50]
        seqs = [i["seq"] for e in events for i in e["data"]["items"]]
        assert seqs == list(range(1, 151))
        ping_is_next(author)


# --- T023 -------------------------------------------------------------------------------


def test_leitura_num_aparelho_conta_para_o_colaborador(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    _users(realtime_app, "u-1", "u-2")
    conversation_id = open_conversation(clean_engine, ConversationType.DIRECT, "u-1", "u-2")
    message = send(clean_engine, conversation_id, "u-1")

    # Dois aparelhos de B: um le, o outro nunca confirmou a mensagem.
    with (
        connect(realtime_app, "u-1") as author,
        connect(realtime_app, "u-2") as phone,
        connect(realtime_app, "u-2", session_id="sessao-2") as tablet,
    ):
        mark_read(realtime_app, conversation_id, "u-2", message.seq)

        [item] = next_event(author, "receipt.updated")["data"]["items"]
        assert item["deliveryStatus"] == "read"
        # SPEC-028: quem leu recebe o contador novo (`notificationState.updated`).
        for websocket in (phone, tablet):
            next_event(websocket, "notificationState.updated")
        ping_is_next(phone)
        ping_is_next(tablet)


def test_inativado_mantem_o_ultimo_status_das_mensagens_antigas(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    _users(chat_app, "u-1", "u-2")
    conversation_id = open_conversation(clean_engine, ConversationType.DIRECT, "u-1", "u-2")
    read_message = send_rest(chat_app, conversation_id, "u-1", "lida")
    mark_read(chat_app, conversation_id, "u-2", read_message["seq"])
    delivered_message = send_rest(chat_app, conversation_id, "u-1", "entregue")
    list_messages(chat_app, conversation_id, "u-2")

    response = chat_app.client.put(
        "/api/v1/chat/members/u-2",
        json={"status": "inactive", "propertyId": None, "effectiveAt": "2026-12-16T10:00:00Z"},
    )
    assert response.status_code == 204
    chat_app.users.put("u-2", status="inactive")

    statuses = {m["id"]: m["deliveryStatus"] for m in list_messages(chat_app, conversation_id, "u-1")}
    assert statuses == {read_message["id"]: "read", delivered_message["id"]: "delivered"}


# --- T064 -------------------------------------------------------------------------------


def test_mensagem_excluida_perde_o_status_e_as_informacoes(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    from chat_edit import delete
    from chat_receipts import message_info

    _users(realtime_app, "u-1", "u-2", "u-3")
    conversation_id = open_conversation(
        clean_engine, ConversationType.GROUP, "u-1", "u-2", "u-3"
    )
    kept = send_rest(realtime_app, conversation_id, "u-1", "fica")
    by_author = send_rest(realtime_app, conversation_id, "u-1", "apagada")
    # O dono do grupo remove a mensagem de outra pessoa (moderacao, SPEC-031).
    by_moderation = send_rest(realtime_app, conversation_id, "u-2", "removida")
    assert delete(realtime_app, conversation_id, by_author["id"], "u-1").status_code == 200
    assert delete(realtime_app, conversation_id, by_moderation["id"], "u-1").status_code == 200

    with connect(realtime_app, "u-1") as author:
        mark_read(realtime_app, conversation_id, "u-3", by_moderation["seq"])
        # So a mensagem que ficou entra no recibo.
        [item] = next_event(author, "receipt.updated")["data"]["items"]
        assert item["messageId"] == kept["id"]
        ping_is_next(author)

    for viewer, deleted in (("u-1", by_author), ("u-2", by_moderation)):
        [listed] = [m for m in list_messages(realtime_app, conversation_id, viewer) if m["id"] == deleted["id"]]
        assert "deletion" in listed
        assert not {"deliveryStatus", "readCount", "recipientsCount"} & set(listed)
        response = message_info(realtime_app, conversation_id, deleted["id"], viewer)
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "MESSAGE_NOT_FOUND"
