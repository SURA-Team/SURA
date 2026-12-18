"""Entrega das mensagens (SPEC-025, T019; cenario 1.2; decisoes D1 e D2).

- `confirmDelivery` pela conexao de B grava a entrega, e A recebe `receipt.updated` com
  `delivered`;
- `listConversations`, `getConversation` e `listConversationMessages` de B, sem conexao,
  fazem o mesmo (entrega implicita), e uma falha na gravacao nao muda a resposta;
- a confirmacao de mensagem que B nao ve, ou invalida, e ignorada sem fechar a conexao;
- as confirmacoes de uma conexao sao tratadas em sequencia.

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from contextlib import contextmanager

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_realtime import connect
from chat_receipts import (
    ReceiptLogSpy,
    StatusReader,
    confirm,
    list_messages,
    next_event,
    open_conversation,
    ping_is_next,
    receipts_of,
    send_rest,
)
from contract_schemas import assert_asyncapi_schema
from sqlalchemy import Engine

from chat_api.api.dependencies import get_receipt_service
from chat_api.application.receipt_service import ReceiptService
from chat_api.domain.conversation import ConversationType

pytestmark = requires_postgres


def _direct(app: ChatTestApp, engine: Engine) -> str:
    for user_id in ("u-1", "u-2", "u-3"):
        app.users.put(user_id)
    return open_conversation(engine, ConversationType.DIRECT, "u-1", "u-2")


def _assert_delivered(event: dict, conversation_id: str, message: dict) -> None:
    assert_asyncapi_schema(event, "ReceiptUpdatedEvent")
    data = event["data"]
    assert (data["conversationId"], data["recipientId"]) == (conversation_id, "u-2")
    [item] = data["items"]
    assert (item["messageId"], item["seq"], item["deliveryStatus"]) == (
        message["id"],
        message["seq"],
        "delivered",
    )
    assert "readAt" not in item


def test_cenario_1_2_confirmacao_pela_conexao_chega_ao_autor(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _direct(realtime_app, clean_engine)

    with connect(realtime_app, "u-1") as author, connect(realtime_app, "u-2") as recipient:
        message = send_rest(realtime_app, conversation_id, "u-1")
        # As outras conexoes do autor recebem `sent`, como a resposta do envio.
        assert next_event(author, "message.created")["data"]["message"]["deliveryStatus"] == (
            "sent"
        )
        created = next_event(recipient, "message.created")["data"]["message"]
        assert "deliveryStatus" not in created

        confirm(recipient, message["id"])

        _assert_delivered(next_event(author, "receipt.updated"), conversation_id, message)
        # O recibo nao vai a quem confirmou (FR-007), e a confirmacao nao tem resposta.
        ping_is_next(recipient)
        # A confirmacao repetida nao muda nada nem manda outro evento.
        confirm(recipient, message["id"])
        ping_is_next(recipient)
        ping_is_next(author)

    assert set(receipts_of(clean_engine, conversation_id, "u-2")) == {message["seq"]}
    [own] = list_messages(realtime_app, conversation_id, "u-1")
    assert own["deliveryStatus"] == "delivered"


def test_cenario_1_2_entrega_implicita_nas_tres_buscas(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _direct(realtime_app, clean_engine)
    detail = f"/api/v1/chat/conversations/{conversation_id}"

    searches = [
        lambda: realtime_app.client.get("/api/v1/chat/conversations", headers=token("u-2")),
        lambda: realtime_app.client.get(detail, headers=token("u-2")),
        lambda: realtime_app.client.get(f"{detail}/messages", headers=token("u-2")),
    ]
    with connect(realtime_app, "u-1") as author:
        for search in searches:
            message = send_rest(realtime_app, conversation_id, "u-1")
            next_event(author, "message.created")

            # B abre o aplicativo sem conexao em tempo real.
            response = search()
            assert response.status_code == 200, response.text

            _assert_delivered(next_event(author, "receipt.updated"), conversation_id, message)
            # A busca repetida nao grava de novo nem manda outro evento.
            assert search().status_code == 200
            ping_is_next(author)

    assert set(receipts_of(clean_engine, conversation_id, "u-2")) == {1, 2, 3}


class _BrokenUnitOfWork:
    @contextmanager
    def __call__(self):  # type: ignore[no-untyped-def]
        raise RuntimeError("banco fora do ar")
        yield


def test_falha_na_entrega_implicita_nao_muda_a_resposta(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _direct(chat_app, clean_engine)
    send_rest(chat_app, conversation_id, "u-1")
    log = ReceiptLogSpy()
    chat_app.client.app.dependency_overrides[get_receipt_service] = lambda: ReceiptService(  # type: ignore[attr-defined]
        _BrokenUnitOfWork(),  # type: ignore[arg-type]
        StatusReader(),
        log,
    )

    listed = chat_app.client.get("/api/v1/chat/conversations", headers=token("u-2"))
    detail = chat_app.client.get(
        f"/api/v1/chat/conversations/{conversation_id}", headers=token("u-2")
    )
    messages = list_messages(chat_app, conversation_id, "u-2")

    assert (listed.status_code, detail.status_code) == (200, 200)
    assert [m["seq"] for m in messages] == [1]
    assert [call["origin"] for call in log.failed_calls] == ["fetch", "fetch", "fetch"]
    assert receipts_of(clean_engine, conversation_id, "u-2") == {}


def test_confirmacao_invalida_ou_de_mensagem_que_nao_ve_e_ignorada(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _direct(realtime_app, clean_engine)

    with connect(realtime_app, "u-1") as author, connect(realtime_app, "u-3") as outsider:
        message = send_rest(realtime_app, conversation_id, "u-1")
        next_event(author, "message.created")

        # `u-3` nao participa; o autor confirmando a propria; identificadores invalidos.
        confirm(outsider, message["id"])
        confirm(author, message["id"])
        for payload in (
            {"action": "confirmDelivery", "messageId": "nao-e-uuid"},
            {"action": "confirmDelivery", "messageId": "x" * 65},
            {"action": "confirmDelivery", "messageId": 42},
            {"action": "confirmDelivery"},
        ):
            outsider.send_json(payload)
        outsider.send_text("nao e json")

        # A conexao continua aberta e nada chega ao autor.
        ping_is_next(outsider)
        ping_is_next(author)

    assert receipts_of(clean_engine, conversation_id, "u-3") == {}
    assert receipts_of(clean_engine, conversation_id, "u-1") == {}


def test_confirmacoes_de_uma_conexao_sao_tratadas_em_sequencia(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _direct(realtime_app, clean_engine)

    with connect(realtime_app, "u-1") as author, connect(realtime_app, "u-2") as recipient:
        messages = [send_rest(realtime_app, conversation_id, "u-1") for _ in range(5)]
        for _ in messages:
            next_event(author, "message.created")
            next_event(recipient, "message.created")

        for message in messages:
            confirm(recipient, message["id"])
        # O `pong` so sai depois das cinco confirmacoes, tratadas uma de cada vez.
        ping_is_next(recipient)
        assert set(receipts_of(clean_engine, conversation_id, "u-2")) == {1, 2, 3, 4, 5}

        events = [next_event(author, "receipt.updated") for _ in messages]
        assert [e["data"]["items"][0]["seq"] for e in events] == [1, 2, 3, 4, 5]
