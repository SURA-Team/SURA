"""Favorita de um grupo de que o colaborador saiu (SPEC-034, T042; cenario 2.5).

A favorita feita enquanto ele participava continua em `listFavoriteMessages`, com a
conversa e a mensagem, sem nova conferencia de leitura (pesquisa R8). Favoritar de novo
depois da saida responde 404 `CONVERSATION_NOT_FOUND`, e desfavoritar continua 204 (D-034-3,
decidida pela Tech Lead em 2026-12-14). Abrir a conversa daquele periodo e da leitura de
quem saiu da SPEC-026 (T051 e T072).

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_pins import assert_error, send
from chat_realtime import create_group, db_now, unit_of_work
from chat_saved import favorite, favorites_data, unfavorite
from sqlalchemy import Engine

from chat_api.domain.participation import LeftReason

pytestmark = requires_postgres


def _leave(engine: Engine, conversation_id: str, user_id: str) -> None:
    with unit_of_work(engine)() as repos:
        assert repos.conversations.close_participation(
            conversation_id, user_id, db_now(engine), LeftReason.LEFT
        )


def test_cenario_2_5_favorita_continua_depois_da_saida(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "dono", "u-2", name="Recepção")
    message_id = send(chat_app, group_id, "dono", body="Telefone do fornecedor")["id"]
    assert favorite(chat_app, group_id, message_id, "u-2").status_code == 204

    _leave(clean_engine, group_id, "u-2")

    data = favorites_data(chat_app, "u-2")
    [item] = data["items"]
    assert item["message"]["id"] == message_id
    assert item["message"]["body"] == "Telefone do fornecedor"
    assert item["message"]["viewerMarks"]["favorite"] is True
    assert item["conversation"] == {"id": group_id, "type": "group", "name": "Recepção"}
    assert data["totalCount"] == 1


def test_quem_saiu_nao_favorita_mas_desfavorita(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "dono", "u-2")
    first, second = (send(chat_app, group_id, "dono")["id"] for _ in range(2))
    favorite(chat_app, group_id, first, "u-2")
    _leave(clean_engine, group_id, "u-2")

    assert_error(favorite(chat_app, group_id, second, "u-2"), 404, "CONVERSATION_NOT_FOUND")
    assert unfavorite(chat_app, group_id, first, "u-2").status_code == 204

    assert favorites_data(chat_app, "u-2")["totalCount"] == 0
