"""Lista de favoritas no banco (SPEC-034, T041; cenarios 2.1 e 2.4; pesquisa R10).

- Ordem pela data da mensagem, da mais recente, com desempate pelo `id` quando duas tem a
  mesma data;
- cursor estavel: uma favorita nova, mais recente, nao repete nem pula itens das paginas
  seguintes;
- `totalCount` conta todas as favoritas da pessoa, em qualquer pagina;
- a mensagem apagada do banco (o expurgo do ADR-059) leva a favorita junto (`CASCADE`).

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from datetime import timedelta

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_pins import send
from chat_realtime import create_group, db_now
from chat_saved import all_favorite_ids, favorite, favorite_rows, favorites_data
from sqlalchemy import Engine, text

pytestmark = requires_postgres


def _set_created_at(engine: Engine, message_id: str, at) -> None:  # type: ignore[no-untyped-def]
    with engine.begin() as connection:
        connection.execute(
            text("UPDATE messages SET created_at = :at WHERE id = :id"),
            {"at": at, "id": message_id},
        )


def _group_with_messages(chat_app: ChatTestApp, engine: Engine, count: int) -> tuple[str, list]:
    for user_id in ("dono", "u-2"):
        chat_app.users.put(user_id)
    group_id = create_group(engine, "dono", "u-2")
    ids = [send(chat_app, group_id, "u-2", body=f"Aviso {n}")["id"] for n in range(count)]
    return group_id, ids


def test_ordem_pela_data_da_mensagem_e_nao_pela_hora_da_marcacao(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group_with_messages(chat_app, clean_engine, 3)
    # Marca da mais nova para a mais antiga: a lista segue a data da mensagem.
    for message_id in reversed(ids):
        favorite(chat_app, group_id, message_id, "dono")

    assert all_favorite_ids(chat_app, "dono", limit=10) == list(reversed(ids))


def test_mesma_data_desempata_pelo_id_e_o_cursor_nao_repete_nem_pula(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group_with_messages(chat_app, clean_engine, 5)
    for message_id in ids:
        favorite(chat_app, group_id, message_id, "dono")
    # Depois de favoritar: a lista nao confere a leitura de novo (pesquisa R8).
    same_at = db_now(clean_engine) - timedelta(minutes=5)
    for message_id in ids:
        _set_created_at(clean_engine, message_id, same_at)

    listed = all_favorite_ids(chat_app, "dono", limit=2)

    assert listed == sorted(ids, key=uuid.UUID, reverse=True)


def test_favorita_nova_nao_muda_as_paginas_seguintes(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group_with_messages(chat_app, clean_engine, 5)
    for message_id in ids[:4]:
        favorite(chat_app, group_id, message_id, "dono")
    first = favorites_data(chat_app, "dono", limit=2)

    # Entre uma pagina e outra, a pessoa favorita uma mensagem mais recente.
    favorite(chat_app, group_id, ids[4], "dono")
    second = favorites_data(chat_app, "dono", limit=2, cursor=first["nextCursor"])

    assert [item["message"]["id"] for item in first["items"]] == [ids[3], ids[2]]
    assert [item["message"]["id"] for item in second["items"]] == [ids[1], ids[0]]
    assert second["nextCursor"] is None
    assert second["totalCount"] == 5


def test_total_conta_todas_as_paginas_e_so_as_da_pessoa(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group_with_messages(chat_app, clean_engine, 3)
    for message_id in ids:
        favorite(chat_app, group_id, message_id, "dono")
    favorite(chat_app, group_id, ids[0], "u-2")

    page = favorites_data(chat_app, "dono", limit=1)

    assert len(page["items"]) == 1
    assert page["totalCount"] == 3
    assert favorites_data(chat_app, "u-2")["totalCount"] == 1


def test_mensagem_apagada_do_banco_leva_a_favorita(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group_with_messages(chat_app, clean_engine, 2)
    for message_id in ids:
        favorite(chat_app, group_id, message_id, "dono")

    # Como o expurgo do ADR-059: a mensagem sai do banco, e a favorita sai pelo CASCADE.
    with clean_engine.begin() as connection:
        connection.execute(text("DELETE FROM messages WHERE id = :id"), {"id": ids[0]})

    assert favorite_rows(clean_engine) == 1
    data = favorites_data(chat_app, "dono")
    assert [item["message"]["id"] for item in data["items"]] == [ids[1]]
    assert data["totalCount"] == 1
