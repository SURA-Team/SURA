"""Reacoes de ponta a ponta no banco (SPEC-030, T017; cenarios 1.1 a 1.5; pesquisa R1 e R9;
plano, N1, N12 e N13). Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_edit import delete
from chat_pins import PUBLISH_GENERAL, assert_error, send
from chat_reactions import (
    HEART,
    PARTY,
    THUMBS,
    general_channel_with,
    message_in_list,
    property_channel_with,
    react,
    reaction_rows,
    reactions_of,
    unreact,
)
from chat_realtime import add_member, create_group, unit_of_work
from sqlalchemy import Engine

pytestmark = requires_postgres


def _group(chat_app: ChatTestApp, engine: Engine, *members: str) -> tuple[str, str]:
    for user_id in ("dono", *members):
        chat_app.users.put(user_id)
    group_id = create_group(engine, "dono", *members)
    return group_id, send(chat_app, group_id, "dono", body="Reuniao as 15h")["id"]


def test_cenario_1_1_contagem_aparece_para_todos(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _group(chat_app, clean_engine, "u-2", "u-3")

    react(chat_app, group_id, message_id, "u-2", THUMBS)
    react(chat_app, group_id, message_id, "u-3", THUMBS)
    react(chat_app, group_id, message_id, "dono", HEART)

    for viewer, mine in (("dono", HEART), ("u-2", THUMBS), ("u-3", THUMBS)):
        reactions = message_in_list(chat_app, group_id, message_id, viewer)["reactions"]
        assert [(r["emoji"], r["count"]) for r in reactions] == [(THUMBS, 2), (HEART, 1)]
        assert [r["emoji"] for r in reactions if r["reactedByMe"]] == [mine]


def test_cenario_1_2_retirar_tira_a_contagem(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id, message_id = _group(chat_app, clean_engine, "u-2")
    react(chat_app, group_id, message_id, "u-2", THUMBS)

    assert unreact(chat_app, group_id, message_id, "u-2").status_code == 204

    assert "reactions" not in message_in_list(chat_app, group_id, message_id, "dono")
    assert reaction_rows(clean_engine) == 0


def test_cenario_1_3_lista_de_quem_reagiu_com_o_emoji_de_cada_um(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _group(chat_app, clean_engine, "u-2", "u-3")
    react(chat_app, group_id, message_id, "u-2", THUMBS)
    react(chat_app, group_id, message_id, "u-3", HEART)
    react(chat_app, group_id, message_id, "dono", THUMBS)

    data = reactions_of(chat_app, group_id, message_id, "u-3").json()["data"]

    assert [(i["user"]["id"], i["emoji"]) for i in data["items"]] == [
        ("dono", THUMBS),
        ("u-3", HEART),
        ("u-2", THUMBS),
    ]
    assert [(s["emoji"], s["count"], s["reactedByMe"]) for s in data["summary"]] == [
        (THUMBS, 2, False),
        (HEART, 1, True),
    ]
    only_thumbs = reactions_of(chat_app, group_id, message_id, "u-3", emoji=THUMBS).json()
    assert [i["user"]["id"] for i in only_thumbs["data"]["items"]] == ["dono", "u-2"]


def test_lista_de_quem_reagiu_pagina_por_cursor(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _group(chat_app, clean_engine, "u-2", "u-3", "u-4")
    for user_id in ("u-2", "u-3", "u-4"):
        react(chat_app, group_id, message_id, user_id, THUMBS)

    first = reactions_of(chat_app, group_id, message_id, "dono", limit=2).json()["data"]
    second = reactions_of(
        chat_app, group_id, message_id, "dono", limit=2, cursor=first["nextCursor"]
    ).json()["data"]

    assert [i["user"]["id"] for i in first["items"]] == ["u-4", "u-3"]
    assert [i["user"]["id"] for i in second["items"]] == ["u-2"]
    assert second["nextCursor"] is None


def test_cenario_1_4_quem_so_le_o_canal_geral_reage(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("rh", "leitor"):
        chat_app.users.put(user_id)
    general_id = general_channel_with(clean_engine, "rh", "leitor")
    message_id = send(chat_app, general_id, "rh", PUBLISH_GENERAL, body="Aviso geral")["id"]

    response = react(chat_app, general_id, message_id, "leitor", PARTY)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["reactions"] == [
        {"emoji": PARTY, "count": 1, "reactedByMe": True}
    ]


def test_cenario_1_5_trocar_o_emoji_fica_uma_so_reacao(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _group(chat_app, clean_engine, "u-2")
    react(chat_app, group_id, message_id, "u-2", THUMBS)

    response = react(chat_app, group_id, message_id, "u-2", HEART)

    assert response.json()["data"]["reactions"] == [
        {"emoji": HEART, "count": 1, "reactedByMe": True}
    ]
    assert reaction_rows(clean_engine) == 1


def test_mesmo_emoji_de_novo_nao_muda_nada(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id, message_id = _group(chat_app, clean_engine, "u-2")
    react(chat_app, group_id, message_id, "u-2", THUMBS)

    response = react(chat_app, group_id, message_id, "u-2", THUMBS)

    assert response.status_code == 200
    assert response.json()["data"]["reactions"][0]["count"] == 1
    assert reaction_rows(clean_engine) == 1


def test_mensagem_de_antes_da_entrada_404(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id, message_id = _group(chat_app, clean_engine, "u-2")
    chat_app.users.put("novo")
    add_member(clean_engine, group_id, "novo")

    assert_error(react(chat_app, group_id, message_id, "novo", THUMBS), 404, "MESSAGE_NOT_FOUND")
    assert_error(reactions_of(chat_app, group_id, message_id, "novo"), 404, "MESSAGE_NOT_FOUND")


def test_mensagem_excluida_404_e_sem_reactions(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _group(chat_app, clean_engine, "u-2")
    react(chat_app, group_id, message_id, "u-2", THUMBS)

    assert delete(chat_app, group_id, message_id, "dono").status_code in (200, 204)

    assert_error(react(chat_app, group_id, message_id, "u-2", HEART), 404, "MESSAGE_NOT_FOUND")
    assert "reactions" not in message_in_list(chat_app, group_id, message_id, "u-2")
    # N13: as linhas ficam ate o expurgo.
    assert reaction_rows(clean_engine) == 1


def test_conversa_so_leitura_409(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    chat_app.users.put("ana")
    chat_app.structure.put_property("p-1", status="inactive")
    channel_id = property_channel_with(clean_engine, "p-1", "ana")
    # Gravada direto: a conversa so leitura recusa o envio.
    with unit_of_work(clean_engine)() as repos:
        message, _ = repos.messages.append(channel_id, "ana", str(uuid.uuid4()), "Escala")
    message_id = message.id

    assert_error(
        react(chat_app, channel_id, message_id, "ana", THUMBS),
        409,
        "CONVERSATION_ACTION_NOT_ALLOWED",
    )
    assert reaction_rows(clean_engine) == 0
