"""Expurgo aos 5 anos com fixada, favorita e categoria (SPEC-034, T071; ADR-059, item 3).

A mensagem vencida sai pela rotina da SPEC-026 e leva junto a fixacao, as favoritas e as
marcacoes de categoria, pelo `ON DELETE CASCADE` das tres tabelas (pesquisa R9), sem
extensao do expurgo. A mensagem dentro do prazo fica com as marcacoes dela, e a categoria
da pessoa continua, so sem a marcacao expurgada (caso de borda "apagada pelo prazo de 5
anos").

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_pins import pin, pinned_ids, pinned_rows, send
from chat_realtime import create_group, unit_of_work
from chat_saved import (
    categories_data,
    category_mark_rows,
    category_messages_data,
    favorite,
    favorite_rows,
    favorites_data,
    new_category,
    set_categories,
)
from sqlalchemy import Engine, text

from chat_api.application.message_purge import MessagePurge

pytestmark = requires_postgres


def _age(engine: Engine, message_id: str, months: int) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "UPDATE messages SET created_at = now() - make_interval(months => :months)"
                " WHERE id = CAST(:id AS uuid)"
            ),
            {"id": message_id, "months": months},
        )


def _mark(chat_app: ChatTestApp, group_id: str, message_id: str, category_id: str) -> None:
    assert favorite(chat_app, group_id, message_id, "u-2").status_code == 204
    response = set_categories(chat_app, group_id, message_id, "u-2", [category_id])
    assert response.status_code == 204, response.text


def test_expurgo_leva_fixada_favorita_e_categorias_pelo_cascade(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "dono", "u-2")
    expired = send(chat_app, group_id, "dono", body="Aviso antigo")["id"]
    kept = send(chat_app, group_id, "dono", body="Aviso recente")["id"]
    category_id = new_category(chat_app, "u-2", "Avisos")
    for message_id in (expired, kept):
        _mark(chat_app, group_id, message_id, category_id)
    assert pin(chat_app, group_id, expired, "dono", duration="always").status_code == 200
    assert (pinned_rows(clean_engine), favorite_rows(clean_engine)) == (1, 2)
    assert category_mark_rows(clean_engine) == 2
    _age(clean_engine, expired, months=61)
    _age(clean_engine, kept, months=59)

    report = MessagePurge(unit_of_work(clean_engine), retention_months=60, batch_size=500).run()

    assert not report.failed
    assert report.deleted == 1
    # Item 3 do ADR-059: as tres tabelas perdem as linhas da expurgada, sem extensao.
    assert pinned_rows(clean_engine) == 0
    assert favorite_rows(clean_engine) == 1
    assert category_mark_rows(clean_engine) == 1
    # As listas da pessoa so trazem a que ficou; a categoria continua.
    assert pinned_ids(chat_app, group_id, "u-2") == []
    favorites = favorites_data(chat_app, "u-2")
    assert [item["message"]["id"] for item in favorites["items"]] == [kept]
    assert favorites["totalCount"] == 1
    in_category = category_messages_data(chat_app, "u-2", category_id)
    assert [item["message"]["id"] for item in in_category["items"]] == [kept]
    assert [item["id"] for item in categories_data(chat_app, "u-2")["items"]] == [category_id]
