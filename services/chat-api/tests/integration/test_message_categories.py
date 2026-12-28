"""Categorias no banco (SPEC-034, T056; cenarios 3.2 a 3.6; pesquisa R10).

Criacoes concorrentes nao passam de 20, sob a trava da pessoa; o nome repetido e
conferido pela `name_key` (NFKC, espacos internos e `casefold`, acentos contando);
renomear para o mesmo nome e aceito; `setMessageCategories` substitui o conjunto; excluir
a categoria tira as marcacoes pelo `CASCADE` e nao apaga mensagens. Rodam com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_pins import assert_error, send
from chat_realtime import create_group
from chat_saved import (
    categories_data,
    category_mark_rows,
    category_messages_data,
    category_rows,
    create_category,
    delete_category,
    message_rows,
    new_category,
    rename_category,
    set_categories,
)
from sqlalchemy import Engine, text

pytestmark = requires_postgres


def _group_with_messages(chat_app: ChatTestApp, engine: Engine, count: int) -> tuple[str, list]:
    for user_id in ("dono", "u-2"):
        chat_app.users.put(user_id)
    group_id = create_group(engine, "dono", "u-2")
    return group_id, [send(chat_app, group_id, "u-2")["id"] for _ in range(count)]


def test_cenario_3_6_vinte_e_uma_criacoes_concorrentes_deixam_vinte(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    with ThreadPoolExecutor(max_workers=8) as pool:
        responses = list(
            pool.map(
                lambda number: create_category(chat_app, "dono", f"Categoria {number}"),
                range(21),
            )
        )

    statuses = sorted(response.status_code for response in responses)
    assert statuses == [201] * 20 + [409]
    [refused] = [response for response in responses if response.status_code == 409]
    assert_error(refused, 409, "MESSAGE_CATEGORY_LIMIT_REACHED")
    assert category_rows(clean_engine) == 20
    # O limite e de cada pessoa: outra pessoa ainda cria.
    assert create_category(chat_app, "u-2", "Categoria 0").status_code == 201


def test_mesmo_nome_ao_mesmo_tempo_cria_uma_so(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    with ThreadPoolExecutor(max_workers=4) as pool:
        responses = list(
            pool.map(lambda name: create_category(chat_app, "dono", name), ["Escalas"] * 4)
        )

    assert sorted(response.status_code for response in responses) == [201, 409, 409, 409]
    assert category_rows(clean_engine) == 1


def test_cenario_3_5_nome_repetido_pela_name_key(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    new_category(chat_app, "dono", "Escalas da semana")

    # Caixa, espacos internos e a forma de compatibilidade (NFKC) nao mudam a chave.
    for name in ("ESCALAS DA SEMANA", "Escalas   da semana", "Ｅｓｃａｌａｓ da semana"):
        assert_error(create_category(chat_app, "dono", name), 409, "MESSAGE_CATEGORY_NAME_TAKEN")
    # Acentos contam: e outro nome.
    assert create_category(chat_app, "dono", "Escalás da semana").status_code == 201

    with clean_engine.connect() as connection:
        rows = connection.execute(
            text("SELECT name, name_key FROM message_categories ORDER BY created_at")
        ).all()
    assert [tuple(row) for row in rows] == [
        ("Escalas da semana", "escalas da semana"),
        ("Escalás da semana", "escalás da semana"),
    ]


def test_cenario_3_3_renomear_para_o_mesmo_nome_e_aceito_e_grava_a_chave_nova(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group_with_messages(chat_app, clean_engine, 1)
    category_id = new_category(chat_app, "dono", "Escalas")
    set_categories(chat_app, group_id, ids[0], "dono", [category_id])

    assert rename_category(chat_app, "dono", category_id, "Escalas").status_code == 200
    assert rename_category(chat_app, "dono", category_id, "Plantões").status_code == 200

    with clean_engine.connect() as connection:
        row = connection.execute(text("SELECT name, name_key FROM message_categories")).one()
    assert tuple(row) == ("Plantões", "plantões")
    # A marcacao continua, agora com o nome novo; o nome antigo fica livre.
    assert category_mark_rows(clean_engine) == 1
    assert create_category(chat_app, "dono", "escalas").status_code == 201


def test_cenario_3_2_categorizar_substitui_o_conjunto(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group_with_messages(chat_app, clean_engine, 1)
    a, b, c = (new_category(chat_app, "dono", name) for name in ("A", "B", "C"))

    assert set_categories(chat_app, group_id, ids[0], "dono", [a, b]).status_code == 204
    assert set_categories(chat_app, group_id, ids[0], "dono", [b, c]).status_code == 204
    # Repetir o mesmo conjunto nao duplica.
    assert set_categories(chat_app, group_id, ids[0], "dono", [b, c]).status_code == 204

    with clean_engine.connect() as connection:
        marked = set(
            connection.execute(
                text("SELECT category_id::text FROM message_category_marks")
            ).scalars()
        )
    assert marked == {b, c}
    counts = {item["id"]: item["messagesCount"] for item in categories_data(chat_app, "dono")["items"]}
    assert counts == {a: 0, b: 1, c: 1}


def test_marcacao_guarda_o_dono_e_a_conversa_da_mensagem(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group_with_messages(chat_app, clean_engine, 1)
    category_id = new_category(chat_app, "dono", "Escalas")

    set_categories(chat_app, group_id, ids[0], "dono", [category_id])

    with clean_engine.connect() as connection:
        row = connection.execute(
            text(
                "SELECT owner_user_id, conversation_id::text, message_id::text"
                " FROM message_category_marks"
            )
        ).one()
    assert tuple(row) == ("dono", group_id, ids[0])


def test_cenario_3_4_excluir_tira_as_marcacoes_e_nao_apaga_mensagens(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group_with_messages(chat_app, clean_engine, 3)
    escalas = new_category(chat_app, "dono", "Escalas")
    feriados = new_category(chat_app, "dono", "Feriados")
    for message_id in ids:
        set_categories(chat_app, group_id, message_id, "dono", [escalas, feriados])
    assert category_mark_rows(clean_engine) == 6

    assert delete_category(chat_app, "dono", escalas).status_code == 204

    assert category_mark_rows(clean_engine) == 3
    assert message_rows(clean_engine) == 3
    assert category_messages_data(chat_app, "dono", feriados)["totalCount"] == 3
    assert_error(delete_category(chat_app, "dono", escalas), 404, "MESSAGE_CATEGORY_NOT_FOUND")


def test_mensagem_apagada_do_banco_leva_a_marcacao(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group_with_messages(chat_app, clean_engine, 2)
    category_id = new_category(chat_app, "dono", "Escalas")
    for message_id in ids:
        set_categories(chat_app, group_id, message_id, "dono", [category_id])

    # O expurgo do ADR-059 apaga a mensagem; a marcacao sai pelo `CASCADE`.
    with clean_engine.begin() as connection:
        connection.execute(text("DELETE FROM messages WHERE id = :id"), {"id": ids[0]})

    data = category_messages_data(chat_app, "dono", category_id)
    assert [item["message"]["id"] for item in data["items"]] == [ids[1]]
    assert data["totalCount"] == 1
    assert categories_data(chat_app, "dono")["items"][0]["messagesCount"] == 1


def test_lista_da_categoria_percorre_todas_as_paginas_sem_repetir(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group_with_messages(chat_app, clean_engine, 5)
    category_id = new_category(chat_app, "dono", "Escalas")
    for message_id in ids:
        set_categories(chat_app, group_id, message_id, "dono", [category_id])
    # Mesma data em todas: o desempate e pelo `id`.
    with clean_engine.begin() as connection:
        connection.execute(text("UPDATE messages SET created_at = now()"))

    seen: list[str] = []
    params: dict = {"limit": 2}
    while True:
        data = category_messages_data(chat_app, "dono", category_id, **params)
        seen.extend(item["message"]["id"] for item in data["items"])
        if data["nextCursor"] is None:
            break
        params = {"limit": 2, "cursor": data["nextCursor"]}

    assert sorted(seen) == sorted(ids)
    assert len(seen) == len(set(seen))
