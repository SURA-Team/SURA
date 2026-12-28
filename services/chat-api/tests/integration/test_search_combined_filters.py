"""Filtros combinados da busca (SPEC-033, T036; cenario 3.5 e a busca so com filtro).

Os filtros se combinam entre si e com a palavra; quando nenhuma mensagem atende, a pagina
vem vazia (o aplicativo mostra o vazio com "Limpar filtros", CHAT 33.04). Sem `q`, a busca
so com filtro vale e traz o comeco da mensagem como trecho. Rodam com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_saved import new_category, set_categories
from chat_search import create_group_api, found_ids, search_data, send
from sqlalchemy import Engine

pytestmark = requires_postgres


def test_cenario_3_5_filtros_combinados_sem_resultado_dao_pagina_vazia(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = create_group_api(chat_app, "gerente", "u-2")
    other_id = create_group_api(chat_app, "u-2", "u-3")
    target = send(chat_app, group_id, "gerente", "escala da semana")
    send(chat_app, group_id, "u-2", "escala minha")
    send(chat_app, other_id, "u-3", "escala de outro grupo")
    category_id = new_category(chat_app, "u-2", "Escalas")
    assert set_categories(chat_app, group_id, target["id"], "u-2", [category_id]).status_code == 204

    all_filters = {
        "q": "escala",
        "senderId": "gerente",
        "conversationId": group_id,
        "categoryId": category_id,
        "createdFrom": "2000-01-01T00:00:00Z",
        "createdTo": "2999-01-01T00:00:00Z",
    }
    assert found_ids(chat_app, "u-2", **all_filters) == [target["id"]]
    for change in (
        {"senderId": "u-3"},
        {"conversationId": other_id},
        {"q": "domingo"},
        {"createdTo": "2001-01-01T00:00:00Z"},
    ):
        data = search_data(chat_app, "u-2", **{**all_filters, **change})
        assert data == {"items": [], "nextCursor": None}, change


def test_busca_so_com_filtro_sem_q_traz_o_comeco_da_mensagem(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = create_group_api(chat_app, "gerente", "u-2")
    long_text = "Recado " + "muito longo " * 30
    sent = send(chat_app, group_id, "gerente", long_text)

    [item] = search_data(chat_app, "u-2", senderId="gerente")["items"]
    assert item["message"]["id"] == sent["id"]
    assert item["excerpt"].startswith("Recado muito longo")
    assert len(item["excerpt"]) <= 160
