"""Leitura escondida em Solicitacoes (SPEC-025; pesquisa R6, decisao D4; DEC-015 q6).

O estado de Solicitacoes vem do `RequestStatusReader` falso (SPEC-023, #160 sem merge). A
ligacao real (adaptador sobre `request_status` e gancho no aceite) fica para a T059 e a
T060.

- T055 (cenario 3.2, FR-005): com quem recebe em `pending`, a leitura grava so a entrega,
  o autor ve `delivered`, e `getMessageInfo` nao traz `readAt`;
- T056 (cenario 3.3): ao passar a `accepted`, `record_read_on_accept` grava `read_at` com a
  hora do aceite nas mensagens ate o `last_read_seq`, inclusive as anteriores ao aceite que
  ja estavam na tela, e o autor recebe `receipt.updated` com `read`.

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_realtime import connect, unit_of_work
from chat_receipts import (
    ReceiptLogSpy,
    StatusReader,
    list_messages,
    mark_read,
    message_info,
    next_event,
    open_conversation,
    ping_is_next,
    receipt_service,
    receipts_of,
    send,
    use_request_status,
)
from contract_schemas import assert_asyncapi_schema
from sqlalchemy import Engine

from chat_api.domain.conversation import ConversationType

pytestmark = requires_postgres


def _pending_direct(app: ChatTestApp, engine: Engine, reader: StatusReader) -> str:
    for user_id in ("u-1", "u-2"):
        app.users.put(user_id)
    conversation_id = open_conversation(engine, ConversationType.DIRECT, "u-1", "u-2")
    reader.statuses[(conversation_id, "u-2")] = "pending"
    use_request_status(app, reader)
    return conversation_id


# --- T055 -------------------------------------------------------------------------------


def test_cenario_3_2_em_solicitacoes_o_autor_ve_so_entregue(
    realtime_app: ChatTestApp, clean_engine: Engine, request_status: StatusReader
) -> None:
    conversation_id = _pending_direct(realtime_app, clean_engine, request_status)
    first = send(clean_engine, conversation_id, "u-1", "primeira")
    second = send(clean_engine, conversation_id, "u-1", "segunda")

    with connect(realtime_app, "u-1") as author:
        # Quem recebe abre a solicitacao sem aceitar.
        mark_read(realtime_app, conversation_id, "u-2", second.seq)

        event = next_event(author, "receipt.updated")
        assert_asyncapi_schema(event, "ReceiptUpdatedEvent")
        items = event["data"]["items"]
        assert [i["deliveryStatus"] for i in items] == ["delivered", "delivered"]
        assert all("readAt" not in i for i in items)
        ping_is_next(author)

    stored = receipts_of(clean_engine, conversation_id, "u-2")
    assert set(stored) == {first.seq, second.seq}
    assert all(row.read_at is None for row in stored.values())
    statuses = {m["seq"]: m["deliveryStatus"] for m in list_messages(realtime_app, conversation_id, "u-1")}
    assert statuses == {first.seq: "delivered", second.seq: "delivered"}

    response = message_info(realtime_app, conversation_id, second.id, "u-1")
    assert response.status_code == 200
    [recipient] = response.json()["data"]["recipients"]
    assert "deliveredAt" in recipient and "readAt" not in recipient


# --- T056 -------------------------------------------------------------------------------


def test_cenario_3_3_aceite_mostra_a_leitura_do_que_ja_estava_na_tela(
    realtime_app: ChatTestApp, clean_engine: Engine, request_status: StatusReader
) -> None:
    conversation_id = _pending_direct(realtime_app, clean_engine, request_status)
    seen = [send(clean_engine, conversation_id, "u-1", f"m{i}") for i in range(2)]
    mark_read(realtime_app, conversation_id, "u-2", seen[-1].seq)
    unseen = send(clean_engine, conversation_id, "u-1", "depois")

    request_status.statuses[(conversation_id, "u-2")] = "accepted"
    log = ReceiptLogSpy()
    service = receipt_service(clean_engine, request_status, log)

    with connect(realtime_app, "u-1") as author:
        with unit_of_work(clean_engine)() as repos:
            conversation = repos.conversations.get(conversation_id)
            assert conversation is not None
            change = service.record_read_on_accept(
                repos, conversation=conversation, recipient_user_id="u-2", correlation_id="c-1"
            )
        assert change is not None and change.messages == 2

        event = next_event(author, "receipt.updated")
        assert_asyncapi_schema(event, "ReceiptUpdatedEvent")
        items = event["data"]["items"]
        assert [(i["seq"], i["deliveryStatus"]) for i in items] == [
            (seen[0].seq, "read"),
            (seen[1].seq, "read"),
        ]
        ping_is_next(author)

    stored = receipts_of(clean_engine, conversation_id, "u-2")
    # A hora da leitura e a do aceite, a mesma nas duas, e nao muda a entrega.
    assert len({stored[m.seq].read_at for m in seen}) == 1
    assert all(stored[m.seq].read_at >= stored[m.seq].delivered_at for m in seen)
    # A mensagem que nao estava na tela nao passa a lida.
    assert unseen.seq not in stored or stored[unseen.seq].read_at is None
    assert [c["origin"] for c in log.recorded_calls] == ["accept"]

    # Repetir o aceite nao muda nada.
    with unit_of_work(clean_engine)() as repos:
        conversation = repos.conversations.get(conversation_id)
        assert conversation is not None
        assert (
            service.record_read_on_accept(
                repos, conversation=conversation, recipient_user_id="u-2", correlation_id=None
            )
            is None
        )
