"""Canal sem recibo (SPEC-025, T054; cenario 3.1, FR-004, SC-002; DEC-006 q1).

Mensagem em canal nao tem `deliveryStatus` para ninguem; `confirmDelivery`, a entrega
implicita e a leitura nao gravam recibo nem mandam evento; e `getMessageInfo` responde 409.

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_realtime import connect
from chat_receipts import (
    NoticeListener,
    confirm,
    count_receipts,
    list_messages,
    mark_read,
    message_info,
    next_event,
    open_conversation,
    ping_is_next,
    send_rest,
)
from sqlalchemy import Engine

from chat_api.domain.conversation import ConversationType

pytestmark = requires_postgres


def test_cenario_3_1_canal_sem_status_sem_recibo_e_sem_informacoes(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-1", "u-2"):
        realtime_app.users.put(user_id)
    channel_id = open_conversation(clean_engine, ConversationType.CHANNEL, "u-1", "u-2")
    listener = NoticeListener()
    try:
        with connect(realtime_app, "u-1") as author, connect(realtime_app, "u-2") as reader:
            message = send_rest(realtime_app, channel_id, "u-1")
            created_for_author = next_event(author, "message.created")["data"]["message"]
            next_event(reader, "message.created")

            # Confirmacao, entrega implicita (lista, detalhe e mensagens) e leitura.
            confirm(reader, message["id"])
            ping_is_next(reader)
            for path in ("/api/v1/chat/conversations", f"/api/v1/chat/conversations/{channel_id}"):
                assert realtime_app.client.get(path, headers=token("u-2")).status_code == 200
            seen_by_reader = list_messages(realtime_app, channel_id, "u-2")
            mark_read(realtime_app, channel_id, "u-2", message["seq"])

            # Nenhum recibo chega ao autor (SC-002).
            ping_is_next(author)

        assert count_receipts(clean_engine) == 0
        assert listener.receipts() == []
    finally:
        listener.close()

    assert "deliveryStatus" not in message
    assert "deliveryStatus" not in created_for_author
    for item in (*seen_by_reader, *list_messages(realtime_app, channel_id, "u-1")):
        assert not {"deliveryStatus", "readCount", "recipientsCount"} & set(item)

    response = message_info(realtime_app, channel_id, message["id"], "u-1")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONVERSATION_ACTION_NOT_ALLOWED"
