"""Thread de ponta a ponta no banco e no tempo real (SPEC-030, T046; cenarios 3.4 e 3.5;
pesquisa R5; plano, N6 e N7). Rodam com `CHAT_TEST_POSTGRES_URL`.

O push e da SPEC-028, ainda sem merge (T041 e T056): aqui se testa a entrada que ela
consome, `SendResult.thread_audience_user_ids`.
"""

from __future__ import annotations

import uuid

import pytest
from chat_app import ChatTestApp, FakeFiles, FakeStructure, FakeUsers
from chat_database import requires_postgres
from chat_mentions import user_mention
from chat_pins import send
from chat_realtime import (
    add_member,
    connect,
    create_group,
    receive_json_within,
    unit_of_work,
)
from chat_receipts import leave
from chat_threads import delete_message, list_items, send_reply, sent, thread_of
from contract_schemas import assert_asyncapi_schema
from sqlalchemy import Engine

from chat_api.application.message_service import MessageService
from chat_api.application.profile_resolver import FreshUserLookup, ProfileResolver
from chat_api.domain.mention import MentionInput, MentionType
from chat_api.domain.permissions import Principal

pytestmark = requires_postgres

def _group(app: ChatTestApp, engine: Engine, *members: str) -> str:
    for user_id in ("dono", *members):
        app.users.put(user_id)
    return create_group(engine, "dono", *members)

def test_cenario_3_4_resposta_fica_na_thread_e_a_raiz_mostra_a_contagem(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine, "u-ana")
    root = send(chat_app, group_id, "u-ana", body="Quem cobre o turno?")
    first = sent(send_reply(chat_app, group_id, "dono", "Eu", thread_root=root["id"]))
    second = sent(send_reply(chat_app, group_id, "u-ana", "Obrigada", thread_root=root["id"]))
    after = send(chat_app, group_id, "dono", body="Outro assunto")

    items = list_items(chat_app, group_id, "u-ana")

    # A resposta em thread fica fora da lista principal (N6).
    assert [item["id"] for item in items] == [root["id"], after["id"]]
    assert items[0]["thread"] == {"replyCount": 2, "lastReplyAt": second["createdAt"]}
    assert "thread" not in items[1]
    page = thread_of(chat_app, group_id, root["id"], "u-ana").json()["data"]
    assert page["root"]["id"] == root["id"]
    assert [item["id"] for item in page["items"]] == [first["id"], second["id"]]
    assert all(item["threadRootId"] == root["id"] for item in page["items"])

def test_resposta_excluida_sai_da_contagem_e_fica_na_thread_como_aviso(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine, "u-ana")
    root = send(chat_app, group_id, "u-ana", body="Raiz")
    first = sent(send_reply(chat_app, group_id, "dono", "um", thread_root=root["id"]))
    sent(send_reply(chat_app, group_id, "dono", "dois", thread_root=root["id"]))

    delete_message(chat_app, group_id, first["id"], "dono")

    assert list_items(chat_app, group_id, "u-ana")[0]["thread"]["replyCount"] == 1
    deleted = thread_of(chat_app, group_id, root["id"], "u-ana").json()["data"]["items"][0]
    assert deleted["id"] == first["id"]
    assert deleted["threadRootId"] == root["id"]
    assert "deletion" in deleted and "body" not in deleted

def test_contagem_e_thread_respeitam_o_periodo_de_quem_le(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine, "u-ana", "u-novo")
    root = send(chat_app, group_id, "u-ana", body="Raiz")
    leave(clean_engine, group_id, "u-novo")
    sent(send_reply(chat_app, group_id, "dono", "fora do periodo", thread_root=root["id"]))
    add_member(clean_engine, group_id, "u-novo")
    late = sent(send_reply(chat_app, group_id, "dono", "no periodo", thread_root=root["id"]))

    root_item = next(i for i in list_items(chat_app, group_id, "u-novo") if i["id"] == root["id"])
    page = thread_of(chat_app, group_id, root["id"], "u-novo").json()["data"]

    assert root_item["thread"]["replyCount"] == 1
    assert [item["id"] for item in page["items"]] == [late["id"]]

def test_raiz_de_antes_da_entrada_nao_abre_thread(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine, "u-ana")
    root = send(chat_app, group_id, "u-ana", body="Antes")
    chat_app.users.put("u-novo")
    add_member(clean_engine, group_id, "u-novo")

    assert thread_of(chat_app, group_id, root["id"], "u-novo").status_code == 404
    assert (
        send_reply(chat_app, group_id, "u-novo", "oi", thread_root=root["id"]).status_code
        == 404
    )

def test_resposta_em_thread_chega_e_a_raiz_vai_de_novo_com_a_contagem(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(realtime_app, clean_engine, "u-ana")
    root = send(realtime_app, group_id, "u-ana", body="Raiz")

    with connect(realtime_app, "u-ana") as ana:
        reply = sent(send_reply(realtime_app, group_id, "dono", "Eu", thread_root=root["id"]))

        # O `messageUpdated` e tratado na hora, fora da fila da conversa (SPEC-031): os
        # dois eventos podem chegar em qualquer ordem, e o aparelho nao depende dela.
        events = {event["type"]: event for event in (receive_json_within(ana) for _ in range(2))}
        created = events["message.created"]
        assert_asyncapi_schema(created, "MessageCreatedEvent")
        assert created["data"]["message"]["id"] == reply["id"]
        assert created["data"]["message"]["threadRootId"] == root["id"]

        updated = events["message.updated"]
        assert_asyncapi_schema(updated, "MessageUpdatedEvent")
        assert updated["data"]["message"]["id"] == root["id"]
        assert updated["data"]["message"]["thread"]["replyCount"] == 1

def test_citacao_no_evento_segue_o_periodo_de_quem_recebe(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(realtime_app, clean_engine, "u-ana")
    original = send(realtime_app, group_id, "u-ana", body="Antes da entrada")
    realtime_app.users.put("u-novo")
    add_member(clean_engine, group_id, "u-novo")

    with connect(realtime_app, "u-ana") as ana, connect(realtime_app, "u-novo") as novo:
        sent(send_reply(realtime_app, group_id, "dono", "Sobre", reply_to=original["id"]))

        for_ana = receive_json_within(ana)["data"]["message"]["replyTo"]
        for_novo = receive_json_within(novo)["data"]["message"]["replyTo"]

    assert for_ana["excerpt"] == "Antes da entrada"
    assert for_novo == {"messageId": original["id"], "unavailable": True}

# --- Cenario 3.5: a plateia, entrada do push da SPEC-028 -----------------------------

@pytest.fixture
def messages(clean_engine: Engine) -> MessageService:
    users = FakeUsers()
    for user_id in ("dono", "u-ana", "u-bruno", "u-carla", "u-dani"):
        users.put(user_id)
    profiles = ProfileResolver(users=users, structure=FakeStructure(), files=FakeFiles())
    return MessageService(unit_of_work(clean_engine), FreshUserLookup(users, profiles), profiles)

def _reply(
    service: MessageService,
    conversation_id: str,
    user_id: str,
    body: str,
    root_id: str,
    *mentions: MentionInput,
) -> tuple[str, ...]:
    result = service.send_message(
        Principal(user_id=user_id, permissions=()),
        conversation_id,
        str(uuid.uuid4()),
        body,
        access_token=None,
        correlation_id="corr",
        mentions=mentions,
        thread_root_id=root_id,
    )
    return result.thread_audience_user_ids

def test_cenario_3_5_plateia_da_thread(messages: MessageService, clean_engine: Engine) -> None:
    group_id = create_group(clean_engine, "dono", "u-ana", "u-bruno", "u-carla", "u-dani")
    root = messages.send_message(
        Principal(user_id="u-ana", permissions=()),
        group_id,
        str(uuid.uuid4()),
        "Quem cobre?",
        access_token=None,
        correlation_id="corr",
    ).view.message

    # Primeira resposta: so o autor da raiz.
    assert _reply(messages, group_id, "u-bruno", "Eu", root.id) == ("u-ana",)
    # Segunda, com mencao: autor da raiz, quem ja respondeu e o mencionado; nunca quem
    # responde, nem quem so participa (`u-dani`).
    body = "@Carla confirma?"
    mention = user_mention(body, "Carla", "u-carla")
    audience = _reply(
        messages,
        group_id,
        "dono",
        body,
        root.id,
        MentionInput(MentionType.USER, mention["offset"], mention["length"], "u-carla"),
    )
    assert audience == ("u-ana", "u-bruno", "u-carla")

def test_plateia_vazia_fora_da_thread(messages: MessageService, clean_engine: Engine) -> None:
    group_id = create_group(clean_engine, "dono", "u-ana")

    result = messages.send_message(
        Principal(user_id="dono", permissions=()),
        group_id,
        str(uuid.uuid4()),
        "oi",
        access_token=None,
        correlation_id="corr",
    )

    assert result.thread_audience_user_ids == ()

def test_plateia_sem_quem_saiu(messages: MessageService, clean_engine: Engine) -> None:
    group_id = create_group(clean_engine, "dono", "u-ana", "u-bruno")
    root = messages.send_message(
        Principal(user_id="u-ana", permissions=()),
        group_id,
        str(uuid.uuid4()),
        "Raiz",
        access_token=None,
        correlation_id="corr",
    ).view.message
    _reply(messages, group_id, "u-bruno", "um", root.id)
    leave(clean_engine, group_id, "u-bruno")

    assert _reply(messages, group_id, "dono", "dois", root.id) == ("u-ana",)

_ = delete_message  # usado nos testes acima
