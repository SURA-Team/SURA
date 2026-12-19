"""Citacao de ponta a ponta no banco (SPEC-030, T045; cenarios 3.1 a 3.3; pesquisa R4;
DEC-017 q3). Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_pins import assert_error, send
from chat_realtime import add_member, create_group
from chat_threads import delete_message, list_items, send_reply, sent
from sqlalchemy import Engine, text

from chat_api.domain.reply import EXCERPT_MAX_LENGTH

pytestmark = requires_postgres


def _group(chat_app: ChatTestApp, engine: Engine) -> str:
    for user_id in ("dono", "u-ana", "u-novo"):
        chat_app.users.put(user_id)
    return create_group(engine, "dono", "u-ana")


def _item(items: list[dict], message_id: str) -> dict:
    return next(item for item in items if item["id"] == message_id)


def test_cenario_3_1_resposta_mostra_autor_e_trecho_da_citada(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    original = send(chat_app, group_id, "u-ana", body="**Confere** o 304 " + "x" * 200)

    reply = sent(send_reply(chat_app, group_id, "dono", "Conferido", reply_to=original["id"]))

    quote = _item(list_items(chat_app, group_id, "u-ana"), reply["id"])["replyTo"]
    assert quote["messageId"] == original["id"]
    assert quote["seq"] == original["seq"]
    assert quote["author"]["id"] == "u-ana"
    assert quote["kind"] == "text"
    assert quote["excerpt"].startswith("Confere o 304 ")
    assert len(quote["excerpt"]) == EXCERPT_MAX_LENGTH
    assert reply["replyTo"] == quote


def test_cenario_3_2_seq_da_citada_leva_a_conversa_ate_ela(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    original = send(chat_app, group_id, "u-ana", body="Mensagem antiga")
    for index in range(5):
        send(chat_app, group_id, "dono", body=f"no meio {index}")
    reply = sent(send_reply(chat_app, group_id, "dono", "Sobre isso", reply_to=original["id"]))

    # O aparelho abre a janela em volta do `seq` da citada (`aroundSeq`, SPEC-026).
    around = list_items(
        chat_app, group_id, "u-ana", aroundSeq=reply["replyTo"]["seq"], limit=3
    )

    assert original["id"] in [item["id"] for item in around]


def test_cenario_3_3_citada_apagada_mostra_o_aviso(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    original = send(chat_app, group_id, "u-ana", body="Vou apagar")
    reply = sent(send_reply(chat_app, group_id, "dono", "Respondendo", reply_to=original["id"]))

    delete_message(chat_app, group_id, original["id"], "u-ana")

    quote = _item(list_items(chat_app, group_id, "dono"), reply["id"])["replyTo"]
    assert set(quote) == {"messageId", "seq", "deletion"}
    assert quote["deletion"]["by"] == "author"


def test_citada_editada_aparece_como_ficou(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    original = send(chat_app, group_id, "u-ana", body="Texto antigo")
    reply = sent(send_reply(chat_app, group_id, "dono", "Respondendo", reply_to=original["id"]))

    edit = chat_app.client.patch(
        f"/api/v1/chat/conversations/{group_id}/messages/{original['id']}",
        json={"body": "Texto novo"},
        headers=token("u-ana"),
    )
    assert edit.status_code == 200, edit.text

    quote = _item(list_items(chat_app, group_id, "dono"), reply["id"])["replyTo"]
    assert quote["excerpt"] == "Texto novo"


def test_citada_de_antes_da_entrada_e_indisponivel_para_quem_entrou_depois(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    original = send(chat_app, group_id, "u-ana", body="Antes da entrada")
    add_member(clean_engine, group_id, "u-novo")

    reply = sent(send_reply(chat_app, group_id, "dono", "Depois", reply_to=original["id"]))

    quote = _item(list_items(chat_app, group_id, "u-novo"), reply["id"])["replyTo"]
    assert quote == {"messageId": original["id"], "unavailable": True}
    # Quem ja estava ve a citacao inteira.
    assert "excerpt" in _item(list_items(chat_app, group_id, "u-ana"), reply["id"])["replyTo"]


def test_citada_expurgada_e_indisponivel(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id = _group(chat_app, clean_engine)
    original = send(chat_app, group_id, "u-ana", body="Vai ser expurgada")
    reply = sent(send_reply(chat_app, group_id, "dono", "Respondendo", reply_to=original["id"]))

    with clean_engine.begin() as connection:
        connection.execute(
            text("DELETE FROM messages WHERE id = CAST(:id AS uuid)"), {"id": original["id"]}
        )

    quote = _item(list_items(chat_app, group_id, "dono"), reply["id"])["replyTo"]
    assert quote == {"messageId": original["id"], "unavailable": True}


def test_citada_de_antes_da_entrada_do_autor_e_recusada(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    original = send(chat_app, group_id, "u-ana", body="Antes da entrada")
    add_member(clean_engine, group_id, "u-novo")

    response = send_reply(chat_app, group_id, "u-novo", "Sobre isso", reply_to=original["id"])

    assert_error(response, 404, "MESSAGE_NOT_FOUND")
