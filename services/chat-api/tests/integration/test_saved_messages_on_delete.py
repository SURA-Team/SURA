"""Mensagem excluida sai das fixadas, das favoritas e das categorias (SPEC-034, T068;
caso de borda "apagada pelo autor ou pela moderacao"; FR-006; pesquisa R9; D-034-4).

- Na transacao de `deleteMessage` (SPEC-031), a fixacao, as favoritas e as marcacoes de
  categoria de todos saem; a mensagem fica no banco, so com o aviso.
- Se estava fixada, a vaga fica livre e os participantes recebem
  `conversation.pinnedMessagesUpdated` com a lista nova.
- Fixar, favoritar e categorizar a mensagem excluida responde 404 `MESSAGE_NOT_FOUND`.
- Na leitura da conversa, a excluida vem sem `viewerMarks`.

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_edit import delete
from chat_pins import assert_error, pin, pinned_ids, pinned_rows, send
from chat_realtime import connect, create_group, receive_json_within
from chat_saved import (
    category_mark_rows,
    category_messages_data,
    conversation_messages,
    favorite,
    favorite_rows,
    favorites_data,
    message_rows,
    new_category,
    set_categories,
)
from contract_schemas import assert_asyncapi_schema
from sqlalchemy import Engine

pytestmark = requires_postgres


def _saved_everywhere(
    app: ChatTestApp, engine: Engine, owner: str, member: str, author: str = "u-2"
) -> tuple[str, str, str]:
    """Grupo com uma mensagem de `author` fixada, favoritada pelos dois e categorizada por
    `member`. Devolve o grupo, a mensagem e a categoria."""

    group_id = create_group(engine, owner, member, "u-3")
    message_id = send(app, group_id, author, body="Senha do cofre na recepção")["id"]
    assert pin(app, group_id, message_id, owner).status_code == 200
    for user_id in (owner, member):
        assert favorite(app, group_id, message_id, user_id).status_code == 204
    category_id = new_category(app, member, "Recepção")
    assert set_categories(app, group_id, message_id, member, [category_id]).status_code == 204
    return group_id, message_id, category_id


def _assert_gone(
    app: ChatTestApp, engine: Engine, group_id: str, category_id: str, *users: str
) -> None:
    for user_id in users:
        assert pinned_ids(app, group_id, user_id) == []
        data = favorites_data(app, user_id)
        assert (data["items"], data["totalCount"]) == ([], 0)
    assert category_messages_data(app, "u-2", category_id)["items"] == []
    assert (pinned_rows(engine), favorite_rows(engine), category_mark_rows(engine)) == (0, 0, 0)
    # A mensagem continua no banco, so com o aviso (ADR-059, item 5).
    assert message_rows(engine) == 1


def test_apagada_pelo_autor_sai_das_tres_listas_de_todos(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2", "u-3"):
        chat_app.users.put(user_id)
    group_id, message_id, category_id = _saved_everywhere(chat_app, clean_engine, "dono", "u-2")

    response = delete(chat_app, group_id, message_id, "u-2")

    assert response.status_code == 200, response.text
    assert response.json()["data"]["deletion"]["by"] == "author"
    _assert_gone(chat_app, clean_engine, group_id, category_id, "dono", "u-2")


def test_removida_pela_moderacao_sai_e_libera_a_vaga_da_fixada(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2", "u-3"):
        chat_app.users.put(user_id)
    group_id, message_id, category_id = _saved_everywhere(chat_app, clean_engine, "dono", "u-2")
    others = [send(chat_app, group_id, "u-3")["id"] for _ in range(3)]
    for other in others[:2]:
        assert pin(chat_app, group_id, other, "dono").status_code == 200
    # Com 3 fixadas que o dono ve, a quarta e recusada.
    assert_error(pin(chat_app, group_id, others[2], "dono"), 409, "PINNED_MESSAGES_LIMIT_REACHED")

    response = delete(chat_app, group_id, message_id, "dono")

    assert response.status_code == 200, response.text
    assert response.json()["data"]["deletion"]["by"] == "moderation"
    assert message_id not in pinned_ids(chat_app, group_id, "u-2")
    assert favorites_data(chat_app, "u-2")["totalCount"] == 0
    assert category_messages_data(chat_app, "u-2", category_id)["items"] == []
    # A vaga da excluida ficou livre.
    assert pin(chat_app, group_id, others[2], "dono").status_code == 200
    assert sorted(pinned_ids(chat_app, group_id, "dono")) == sorted(others)


def test_excluida_nao_e_fixada_favoritada_nem_categorizada(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2", "u-3"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "dono", "u-2", "u-3")
    message_id = send(chat_app, group_id, "u-2")["id"]
    category_id = new_category(chat_app, "u-2", "Recepção")
    assert delete(chat_app, group_id, message_id, "u-2").status_code == 200

    assert_error(pin(chat_app, group_id, message_id, "dono"), 404, "MESSAGE_NOT_FOUND")
    assert_error(favorite(chat_app, group_id, message_id, "u-2"), 404, "MESSAGE_NOT_FOUND")
    assert_error(
        set_categories(chat_app, group_id, message_id, "u-2", [category_id]),
        404,
        "MESSAGE_NOT_FOUND",
    )


def test_excluida_vem_sem_viewer_marks_na_conversa(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2", "u-3"):
        chat_app.users.put(user_id)
    group_id, message_id, _ = _saved_everywhere(chat_app, clean_engine, "dono", "u-2")
    kept = send(chat_app, group_id, "u-3")["id"]
    assert favorite(chat_app, group_id, kept, "u-2").status_code == 204
    assert delete(chat_app, group_id, message_id, "u-2").status_code == 200

    response = conversation_messages(chat_app, group_id, "u-2")

    assert response.status_code == 200, response.text
    items = {item["id"]: item for item in response.json()["data"]["items"]}
    assert "viewerMarks" not in items[message_id]
    assert "deletion" in items[message_id]
    assert items[kept]["viewerMarks"]["favorite"] is True


def test_excluida_fixada_envia_as_fixadas_novas(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2", "u-3"):
        realtime_app.users.put(user_id)
    group_id = create_group(clean_engine, "dono", "u-2", "u-3")
    message_id = send(realtime_app, group_id, "u-2")["id"]
    assert pin(realtime_app, group_id, message_id, "dono").status_code == 200

    with connect(realtime_app, "u-3") as websocket:
        assert delete(realtime_app, group_id, message_id, "u-2").status_code == 200

        events = {}
        for _ in range(2):
            event = receive_json_within(websocket)
            events[event["type"]] = event

    assert set(events) == {"message.updated", "conversation.pinnedMessagesUpdated"}
    pinned = events["conversation.pinnedMessagesUpdated"]
    assert_asyncapi_schema(pinned, "PinnedMessagesUpdatedEvent")
    assert pinned["data"] == {"conversationId": group_id, "pinnedMessages": []}
