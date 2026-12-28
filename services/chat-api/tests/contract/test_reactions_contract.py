"""`setMessageReaction`, `removeMessageReaction` e `listMessageReactions` contra o Contrato
OpenAPI de Chat (SPEC-030, T015). Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_pins import assert_error, send
from chat_reactions import HEART, THUMBS, react, reaction_rows, reactions_of, unreact
from chat_realtime import create_group
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

pytestmark = requires_postgres


def _group(chat_app: ChatTestApp, engine: Engine) -> tuple[str, str]:
    for user_id in ("dono", "u-2", "u-9"):
        chat_app.users.put(user_id)
    group_id = create_group(engine, "dono", "u-2")
    return group_id, send(chat_app, group_id, "u-2", body="Reuniao as 15h")["id"]


def test_reagir_devolve_a_mensagem_com_reactions(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _group(chat_app, clean_engine)

    response = react(chat_app, group_id, message_id, "dono", THUMBS)

    assert response.status_code == 200, response.text
    body = response.json()
    assert_openapi_schema(body, "MessageEnvelope")
    assert body["data"]["reactions"] == [{"emoji": THUMBS, "count": 1, "reactedByMe": True}]


def test_retirar_responde_204_sem_corpo_com_ou_sem_reacao(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _group(chat_app, clean_engine)
    react(chat_app, group_id, message_id, "dono", THUMBS)

    first = unreact(chat_app, group_id, message_id, "dono")
    again = unreact(chat_app, group_id, message_id, "dono")

    assert (first.status_code, first.content) == (204, b"")
    assert (again.status_code, again.content) == (204, b"")


def test_lista_de_quem_reagiu_no_formato_do_contrato(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _group(chat_app, clean_engine)
    react(chat_app, group_id, message_id, "dono", THUMBS)
    react(chat_app, group_id, message_id, "u-2", HEART)

    # Com `limit=1` ha proxima pagina: o validador (JSON Schema 2020-12) nao le o
    # `nullable` do OpenAPI 3.0, entao o `null` da ultima pagina e conferido a parte.
    response = reactions_of(chat_app, group_id, message_id, "dono", limit=1)

    assert response.status_code == 200, response.text
    body = response.json()
    assert_openapi_schema(body, "MessageReactionList")
    assert [item["user"]["id"] for item in body["data"]["items"]] == ["u-2"]
    last = reactions_of(
        chat_app, group_id, message_id, "dono", limit=1, cursor=body["data"]["nextCursor"]
    ).json()["data"]
    assert [item["user"]["id"] for item in last["items"]] == ["dono"]
    assert last["nextCursor"] is None


def test_emoji_invalido_400_no_campo_emoji_sem_gravar(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _group(chat_app, clean_engine)

    for value in ("ok", "1", " ", ""):
        error = assert_error(
            react(chat_app, group_id, message_id, "dono", value), 400, "VALIDATION_ERROR"
        )
        assert error["details"]["field"] == "emoji"
    assert reaction_rows(clean_engine) == 0


def test_campo_desconhecido_400(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id, message_id = _group(chat_app, clean_engine)
    response = chat_app.client.put(
        f"/api/v1/chat/conversations/{group_id}/messages/{message_id}/reaction",
        json={"emoji": THUMBS, "extra": 1},
        headers=token("dono"),
    )
    assert_error(response, 400, "VALIDATION_ERROR")


def test_quem_nao_participa_404_conversa(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id, message_id = _group(chat_app, clean_engine)

    assert_error(react(chat_app, group_id, message_id, "u-9", THUMBS), 404, "CONVERSATION_NOT_FOUND")
    assert_error(unreact(chat_app, group_id, message_id, "u-9"), 404, "CONVERSATION_NOT_FOUND")
    assert_error(
        reactions_of(chat_app, group_id, message_id, "u-9"), 404, "CONVERSATION_NOT_FOUND"
    )


def test_mensagem_inexistente_404_mensagem(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id, _ = _group(chat_app, clean_engine)
    missing = str(uuid.uuid4())

    assert_error(react(chat_app, group_id, missing, "dono", THUMBS), 404, "MESSAGE_NOT_FOUND")
    assert_error(reactions_of(chat_app, group_id, missing, "dono"), 404, "MESSAGE_NOT_FOUND")


def test_cursor_invalido_400(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id, message_id = _group(chat_app, clean_engine)
    error = assert_error(
        reactions_of(chat_app, group_id, message_id, "dono", cursor="xyz"), 400, "VALIDATION_ERROR"
    )
    assert error["details"]["field"] == "cursor"
