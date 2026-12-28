"""Contador de não lidas e total do Chat (SPEC-028, T008 e T009; cenários 1.1 a 1.4;
pesquisa R2 e R3; decisões D2 e D3).

- 1.1: as mensagens de outros contam na conversa e no total; a própria não conta;
- 1.2: a leitura zera o contador, diminui o total e avisa só os aparelhos de quem leu,
  inclusive pela outra instância;
- 1.3: a conversa silenciada conta na linha, e não no total;
- 1.4: a conversa em Solicitações ou em Arquivadas não soma no total; grupos e canais,
  sem `request_status`, somam.

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from chat_app import ChatTestApp, FakeStructure, FakeUsers, build_chat_app
from chat_database import postgres_url, requires_postgres
from chat_notifications import (
    archive_request,
    detail,
    list_item,
    mute,
    open_direct,
    read,
    send,
    unread_total,
)
from chat_realtime import connect, create_group, wait_listening
from chat_receipts import next_event, ping_is_next
from contract_schemas import assert_asyncapi_schema
from sqlalchemy import Engine

pytestmark = requires_postgres

USERS = ("u-1", "u-2", "u-3")


def _put_users(users: FakeUsers) -> None:
    for user_id in USERS:
        users.put(user_id)


@pytest.fixture
def app(chat_app: ChatTestApp) -> ChatTestApp:
    _put_users(chat_app.users)
    return chat_app


@pytest.fixture
def live_app(realtime_app: ChatTestApp) -> ChatTestApp:
    _put_users(realtime_app.users)
    return realtime_app


@pytest.fixture
def two_instances(clean_engine: Engine) -> Iterator[tuple[ChatTestApp, ChatTestApp]]:
    users, structure = FakeUsers(), FakeStructure()
    _put_users(users)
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
        for instance in apps:
            wait_listening(instance)
        yield apps[0], apps[1]


def _unread(app: ChatTestApp, conversation_id: str, user_id: str) -> int:
    item = list_item(app, conversation_id, user_id)
    assert item is not None
    return item["unreadCount"]


# Cenário 1.1


def test_cenario_1_1_tres_mensagens_contam_na_conversa_e_no_total(
    app: ChatTestApp, clean_engine: Engine
) -> None:
    first = create_group(clean_engine, "u-1", "u-2", name="Recepção")
    second = create_group(clean_engine, "u-1", "u-3", name="Governança")
    for _ in range(3):
        send(app, first, "u-2")
    send(app, second, "u-3")

    assert _unread(app, first, "u-1") == 3
    assert detail(app, first, "u-1")["unreadCount"] == 3
    assert _unread(app, second, "u-1") == 1
    assert unread_total(app, "u-1") == 4


def test_a_propria_mensagem_nao_conta(app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    send(app, conversation_id, "u-2")
    send(app, conversation_id, "u-1")

    # Quem escreve já viu até a própria mensagem.
    assert _unread(app, conversation_id, "u-1") == 0
    assert unread_total(app, "u-1") == 0
    assert _unread(app, conversation_id, "u-2") == 1
    assert unread_total(app, "u-2") == 1


def test_sem_conversas_o_total_e_zero(app: ChatTestApp) -> None:
    assert unread_total(app, "u-1") == 0


def test_quem_nao_participa_mais_tem_contador_zero(app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "u-1", "u-2", "u-3")
    send(app, conversation_id, "u-2")
    response = app.client.post(
        f"/api/v1/chat/conversations/{conversation_id}/leave",
        headers={"Authorization": "Bearer u-3"},
    )
    assert response.status_code == 204
    send(app, conversation_id, "u-2")

    item = list_item(app, conversation_id, "u-3")
    assert item is not None
    assert item["unreadCount"] == 0
    assert unread_total(app, "u-3") == 0


# Cenário 1.2


def test_cenario_1_2_leitura_zera_e_diminui_o_total(
    app: ChatTestApp, clean_engine: Engine
) -> None:
    first = create_group(clean_engine, "u-1", "u-2")
    second = create_group(clean_engine, "u-1", "u-3")
    for _ in range(3):
        last = send(app, first, "u-2")
    send(app, second, "u-3")

    read(app, first, "u-1", last["seq"] - 1)
    assert _unread(app, first, "u-1") == 1
    assert unread_total(app, "u-1") == 2

    read(app, first, "u-1", last["seq"])
    assert _unread(app, first, "u-1") == 0
    assert unread_total(app, "u-1") == 1


def test_cenario_1_2_leitura_avisa_so_os_aparelhos_de_quem_leu(
    live_app: ChatTestApp, clean_engine: Engine
) -> None:
    # u-3 participa sem ser autor: nao recebe nem o recibo da leitura (SPEC-025).
    first = create_group(clean_engine, "u-1", "u-2", "u-3")
    second = create_group(clean_engine, "u-1", "u-2")
    for _ in range(2):
        last = send(live_app, first, "u-2")
    send(live_app, second, "u-2")

    with (
        connect(live_app, "u-1", session_id="celular") as phone,
        connect(live_app, "u-1", session_id="tablet") as tablet,
        connect(live_app, "u-3") as other,
    ):
        read(live_app, first, "u-1", last["seq"])

        for websocket in (phone, tablet):
            event = next_event(websocket, "notificationState.updated")
            assert_asyncapi_schema(event, "NotificationStateUpdatedEvent")
            assert event["data"] == {
                "conversationId": first,
                "unreadCount": 0,
                "lastReadSeq": last["seq"],
                "unreadTotal": 1,
            }
        # O outro participante não recebe nada.
        ping_is_next(other)


def test_leitura_que_nao_avanca_nao_avisa(live_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    last = send(live_app, conversation_id, "u-2")
    read(live_app, conversation_id, "u-1", last["seq"])

    with connect(live_app, "u-1") as websocket:
        read(live_app, conversation_id, "u-1", last["seq"])
        read(live_app, conversation_id, "u-1", 0)

        ping_is_next(websocket)


def test_cenario_1_2_aviso_atravessa_as_instancias(
    two_instances: tuple[ChatTestApp, ChatTestApp], clean_engine: Engine
) -> None:
    first, second = two_instances
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    last = send(first, conversation_id, "u-2")

    with connect(second, "u-1") as websocket:
        read(first, conversation_id, "u-1", last["seq"])

        event = next_event(websocket, "notificationState.updated")
        assert event["data"]["unreadCount"] == 0
        assert event["data"]["unreadTotal"] == 0


# Cenário 1.3 (T009)


def test_cenario_1_3_silenciada_conta_na_linha_e_nao_no_total(
    app: ChatTestApp, clean_engine: Engine
) -> None:
    muted = create_group(clean_engine, "u-1", "u-2")
    other = create_group(clean_engine, "u-1", "u-3")
    assert mute(app, muted, "u-1", "always").status_code == 200
    for _ in range(2):
        send(app, muted, "u-2")
    send(app, other, "u-3")

    assert _unread(app, muted, "u-1") == 2
    assert unread_total(app, "u-1") == 1
    # O silêncio é de cada um: para quem não silenciou, conta no total.
    send(app, muted, "u-1")
    assert unread_total(app, "u-2") == 1


# Cenário 1.4 (T009)


def test_cenario_1_4_solicitacao_pendente_nao_soma_no_total(
    app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = open_direct(app, "u-1", "u-2")
    send(app, conversation_id, "u-1")
    send(app, conversation_id, "u-1")
    group = create_group(clean_engine, "u-3", "u-2")
    send(app, group, "u-3")

    # A conversa está em Solicitações de u-2: o contador fica nela, fora do total.
    assert detail(app, conversation_id, "u-2")["unreadCount"] == 2
    assert list_item(app, conversation_id, "u-2") is None
    assert unread_total(app, "u-2") == 1


def test_cenario_1_4_solicitacao_arquivada_nao_soma_e_a_aceita_soma(
    app: ChatTestApp, clean_engine: Engine
) -> None:
    archived = open_direct(app, "u-1", "u-2")
    send(app, archived, "u-1")
    archive_request(app, archived, "u-2")
    send(app, archived, "u-1")
    accepted = open_direct(app, "u-3", "u-2")
    send(app, accepted, "u-3")
    # Responder aceita a solicitação (SPEC-023); depois, a nova mensagem soma.
    send(app, accepted, "u-2")
    send(app, accepted, "u-3")

    assert unread_total(app, "u-2") == 1
    assert _unread(app, accepted, "u-2") == 1
