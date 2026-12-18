"""Leitura escondida em Solicitacoes (SPEC-025; pesquisa R6, decisoes D2, D4 e D10;
DEC-015 q6).

- T055 (cenario 3.2, FR-005) e T056 (cenario 3.3), com o `RequestStatusReader` falso:
  com quem recebe em `pending`, a leitura grava so a entrega; ao passar a `accepted`,
  `record_read_on_accept` grava `read_at` com a hora do aceite nas mensagens ate o
  `last_read_seq`, e o autor recebe `receipt.updated` com `read`;
- T059 e T060, de ponta a ponta com o `request_status` real da SPEC-023: a lista de
  Solicitacoes grava a entrega implicita (D2), a leitura fica escondida, o aceite e a
  resposta gravam a leitura do que ja estava na tela (D4) e
  `viewer.awaitingCounterpartAcceptance` mostra a quem enviou que o colega nao aceitou
  (D10).

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from typing import Any

from chat_app import ChatTestApp, token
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
    send_rest,
    use_request_status,
)
from contract_schemas import assert_asyncapi_schema, assert_openapi_schema
from sqlalchemy import Engine

from chat_api.domain.conversation import (
    ConversationShape,
    ConversationType,
    ParticipantRole,
    ViewerContext,
    build_viewer,
)
from chat_api.domain.conversation_request import RequestStatus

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


# --- T059 e T060: com o `request_status` real (SPEC-023), de ponta a ponta -----------------

BASE = "/api/v1/chat"
REQUESTS = f"{BASE}/conversation-requests"


def _request_from_u1(app: ChatTestApp, *bodies: str) -> tuple[str, list[dict[str, Any]]]:
    """u-1 abre a conversa com u-2 e envia: u-2 fica com a solicitacao `pending`."""

    for user_id in ("u-1", "u-2"):
        app.users.put(user_id)
    response = app.client.post(
        f"{BASE}/direct-conversations", json={"userId": "u-2"}, headers=token("u-1")
    )
    assert response.status_code in (200, 201), response.text
    conversation_id = response.json()["data"]["id"]
    return conversation_id, [send_rest(app, conversation_id, "u-1", b) for b in bodies]


def _requests(app: ChatTestApp, user_id: str, folder: str = "inbox") -> list[str]:
    response = app.client.get(REQUESTS, params={"folder": folder}, headers=token(user_id))
    assert response.status_code == 200, response.text
    items = response.json()["data"]["items"]
    for item in items:
        assert_openapi_schema(item, "ConversationRequest")
    return [item["conversationId"] for item in items]


def _viewer(app: ChatTestApp, conversation_id: str, user_id: str) -> dict[str, Any]:
    """`viewer` do detalhe e do item da lista principal, conferidos contra o contrato."""

    response = app.client.get(f"{BASE}/conversations/{conversation_id}", headers=token(user_id))
    assert response.status_code == 200, response.text
    assert_openapi_schema(response.json(), "ConversationEnvelope")
    viewer = response.json()["data"]["viewer"]
    listed = app.client.get(f"{BASE}/conversations", headers=token(user_id))
    assert listed.status_code == 200, listed.text
    for item in listed.json()["data"]["items"]:
        if item["id"] == conversation_id:
            assert_openapi_schema(item, "ConversationSummary")
            assert item["viewer"] == viewer
    return viewer


def _statuses(app: ChatTestApp, conversation_id: str) -> dict[int, str]:
    return {
        m["seq"]: m["deliveryStatus"]
        for m in list_messages(app, conversation_id, "u-1")
        if m["author"]["id"] == "u-1"
    }


def test_t060_lista_de_solicitacoes_grava_a_entrega_e_a_leitura_fica_escondida(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id, sent = _request_from_u1(realtime_app, "primeira", "segunda")
    seqs = [m["seq"] for m in sent]

    with connect(realtime_app, "u-1") as author:
        # Ver a solicitacao na lista e a mensagem ter chegado ao aparelho (decisao D2).
        assert _requests(realtime_app, "u-2") == [conversation_id]
        event = next_event(author, "receipt.updated")
        assert_asyncapi_schema(event, "ReceiptUpdatedEvent")
        assert [(i["seq"], i["deliveryStatus"]) for i in event["data"]["items"]] == [
            (seq, "delivered") for seq in seqs
        ]
        ping_is_next(author)

        # Abrir a solicitacao sem aceitar nao grava a leitura (cenario 3.2, FR-005).
        mark_read(realtime_app, conversation_id, "u-2", seqs[-1])
        ping_is_next(author)

    stored = receipts_of(clean_engine, conversation_id, "u-2")
    assert set(stored) == set(seqs)
    assert all(row.read_at is None for row in stored.values())
    assert _statuses(realtime_app, conversation_id) == {seq: "delivered" for seq in seqs}
    response = message_info(realtime_app, conversation_id, sent[-1]["id"], "u-1")
    assert response.status_code == 200
    [recipient] = response.json()["data"]["recipients"]
    assert "deliveredAt" in recipient and "readAt" not in recipient

    # Listar de novo nao grava nada: a marca `delivered_seq` ja chegou ao fim.
    assert _requests(realtime_app, "u-2") == [conversation_id]
    assert receipts_of(clean_engine, conversation_id, "u-2") == stored


def test_t059_aceite_grava_a_leitura_do_que_estava_na_tela(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id, seen = _request_from_u1(realtime_app, "m0", "m1")
    mark_read(realtime_app, conversation_id, "u-2", seen[-1]["seq"])
    unseen = send_rest(realtime_app, conversation_id, "u-1", "depois")

    with connect(realtime_app, "u-1") as author:
        response = realtime_app.client.post(
            f"{REQUESTS}/{conversation_id}/accept", headers=token("u-2")
        )
        assert response.status_code == 204, response.text

        event = next_event(author, "receipt.updated")
        assert_asyncapi_schema(event, "ReceiptUpdatedEvent")
        assert [(i["seq"], i["deliveryStatus"]) for i in event["data"]["items"]] == [
            (m["seq"], "read") for m in seen
        ]
        ping_is_next(author)

        # Repetir o aceite nao muda nada nem avisa de novo.
        response = realtime_app.client.post(
            f"{REQUESTS}/{conversation_id}/accept", headers=token("u-2")
        )
        assert response.status_code == 204, response.text
        ping_is_next(author)

    stored = receipts_of(clean_engine, conversation_id, "u-2")
    # A hora da leitura e a do aceite, a mesma nas duas (cenario 3.3).
    assert len({stored[m["seq"]].read_at for m in seen}) == 1
    assert all(stored[m["seq"]].read_at >= stored[m["seq"]].delivered_at for m in seen)
    # A mensagem que nao estava na tela nao passa a lida.
    assert unseen["seq"] not in stored or stored[unseen["seq"]].read_at is None
    assert "awaitingCounterpartAcceptance" not in _viewer(realtime_app, conversation_id, "u-1")


def test_t059_responder_aceita_e_grava_a_leitura(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id, seen = _request_from_u1(realtime_app, "m0", "m1")
    mark_read(realtime_app, conversation_id, "u-2", seen[-1]["seq"])
    unseen = send_rest(realtime_app, conversation_id, "u-1", "depois")
    assert all(row.read_at is None for row in receipts_of(clean_engine, conversation_id, "u-2").values())

    # Responder e aceitar (SPEC-023, R6): quem responde viu o que estava acima.
    send_rest(realtime_app, conversation_id, "u-2", "resposta")

    stored = receipts_of(clean_engine, conversation_id, "u-2")
    assert all(stored[m["seq"]].read_at is not None for m in (*seen, unseen))
    # As que ja estavam na tela, com a hora do aceite, a mesma nas duas.
    assert len({stored[m["seq"]].read_at for m in seen}) == 1
    assert _statuses(realtime_app, conversation_id) == {
        m["seq"]: "read" for m in (*seen, unseen)
    }
    assert "awaitingCounterpartAcceptance" not in _viewer(realtime_app, conversation_id, "u-1")


def test_t059_viewer_de_quem_enviou_enquanto_o_colega_nao_aceita(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id, _ = _request_from_u1(realtime_app, "oi")

    assert _viewer(realtime_app, conversation_id, "u-1")["awaitingCounterpartAcceptance"] is True
    # Quem recebe ve o proprio estado, nao o aviso.
    viewer = realtime_app.client.get(
        f"{BASE}/conversations/{conversation_id}", headers=token("u-2")
    ).json()["data"]["viewer"]
    assert viewer["requestStatus"] == "pending"
    assert "awaitingCounterpartAcceptance" not in viewer

    # Arquivar ou excluir nao e mostrado a quem enviou (DEC-015 q3): o aviso continua.
    for action, folder_status in (("archive", "archived"), ("delete", "deleted")):
        path = f"{REQUESTS}/{conversation_id}"
        response = (
            realtime_app.client.delete(path, headers=token("u-2"))
            if action == "delete"
            else realtime_app.client.post(f"{path}/{action}", headers=token("u-2"))
        )
        assert response.status_code == 204, (folder_status, response.text)
        viewer = _viewer(realtime_app, conversation_id, "u-1")
        assert viewer["awaitingCounterpartAcceptance"] is True


def test_t059_viewer_sem_o_aviso_no_grupo_e_sem_o_estado_do_colega() -> None:
    def viewer(shape: ConversationShape, counterpart: RequestStatus | None) -> bool:
        context = ViewerContext(
            role=ParticipantRole.MEMBER,
            participant_can_publish=True,
            has_general_channel_publish=False,
            has_channels_manage=False,
            counterpart_request_status=counterpart,
        )
        return build_viewer(shape, context).awaiting_counterpart_acceptance

    direct = ConversationShape(type=ConversationType.DIRECT, direct_key="u-1|u-2")
    group = ConversationShape(type=ConversationType.GROUP, name="Grupo")
    assert viewer(direct, RequestStatus.PENDING) is True
    assert viewer(direct, RequestStatus.ARCHIVED) is True
    assert viewer(direct, RequestStatus.DELETED) is True
    assert viewer(direct, RequestStatus.ACCEPTED) is False
    assert viewer(direct, None) is False
    assert viewer(group, RequestStatus.PENDING) is False
