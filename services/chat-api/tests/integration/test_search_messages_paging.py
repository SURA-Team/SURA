"""Busca no historico, cenario 1.5 (SPEC-033, T014): paginacao por cursor.

O cursor `(created_at, id)` percorre todos os resultados, sem repetir nem perder, inclusive
com mensagens gravadas no mesmo instante e com mensagens novas chegando entre as paginas.
O cursor de outro `limit` e recusado. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from datetime import UTC, datetime

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_pins import assert_error
from chat_search import (
    all_found_ids,
    create_group_api,
    search,
    search_data,
    send,
    set_created_at,
)
from sqlalchemy import Engine

pytestmark = requires_postgres

SAME_INSTANT = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)


def test_cenario_1_5_cursor_percorre_tudo_sem_repetir_nem_perder(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = create_group_api(chat_app, "dono", "u-2")
    ids = [send(chat_app, group_id, "dono", f"escala item {n}")["id"] for n in range(7)]
    send(chat_app, group_id, "dono", "outro assunto")
    # Tres no mesmo instante: o `id` desempata.
    for message_id in ids[2:5]:
        set_created_at(clean_engine, message_id, SAME_INSTANT)

    for limit in (1, 2, 3, 100):
        found = all_found_ids(chat_app, "u-2", limit=limit, q="escala")
        assert len(found) == len(set(found)) == 7, limit
        assert set(found) == set(ids)
    # Mesma ordem em qualquer tamanho de pagina.
    assert all_found_ids(chat_app, "u-2", limit=1, q="escala") == all_found_ids(
        chat_app, "u-2", limit=3, q="escala"
    )


def test_cenario_1_5_mensagem_nova_entre_paginas_nao_repete_resultado(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = create_group_api(chat_app, "dono", "u-2")
    ids = [send(chat_app, group_id, "dono", f"escala {n}")["id"] for n in range(4)]

    first = search_data(chat_app, "u-2", q="escala", limit=2)
    send(chat_app, group_id, "dono", "escala recem chegada")
    second = search_data(chat_app, "u-2", q="escala", limit=2, cursor=first["nextCursor"])

    seen = [item["message"]["id"] for item in first["items"] + second["items"]]
    assert seen == list(reversed(ids))
    assert second["nextCursor"] is None


def test_cursor_de_outro_limit_e_recusado(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id = create_group_api(chat_app, "dono", "u-2")
    for n in range(3):
        send(chat_app, group_id, "dono", f"escala {n}")
    cursor = search_data(chat_app, "u-2", q="escala", limit=2)["nextCursor"]

    error = assert_error(
        search(chat_app, "u-2", q="escala", limit=3, cursor=cursor), 400, "VALIDATION_ERROR"
    )
    assert error["details"] == {"field": "cursor"}


def test_cenario_1_5_frase_percorre_as_paginas_na_ordem(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    """A frase e conferida depois dos candidatos ordenados (pesquisa R7): a ordem e o
    cursor continuam os mesmos."""

    group_id = create_group_api(chat_app, "dono", "u-2")
    ids = []
    for n in range(6):
        ids.append(send(chat_app, group_id, "dono", f"troca de turno {n}")["id"])
        # As mesmas palavras fora de ordem nao entram.
        send(chat_app, group_id, "dono", f"turno de troca {n}")

    for limit in (1, 4, 100):
        assert all_found_ids(chat_app, "u-2", limit=limit, q="troca de turno") == list(
            reversed(ids)
        ), limit
