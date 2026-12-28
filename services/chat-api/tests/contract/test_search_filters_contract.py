"""Filtros de `searchMessages` e `listSearchPeople` contra o Contrato OpenAPI de Chat
(SPEC-033, T033; historia 3).

Cada filtro (`senderId`, `createdFrom`, `createdTo`, `conversationId`, `categoryId`) devolve
`MessageSearchPage`; o periodo invertido responde 400 no campo `createdTo`; a categoria de
outra pessoa, ou inexistente, 404 `MESSAGE_CATEGORY_NOT_FOUND`. `listSearchPeople` devolve
`ChatProfile` e `nextCursor`, e 503 sem o Servico de Usuarios. Rodam com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import pytest
from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_pins import assert_error
from chat_saved import new_category, set_categories
from chat_search import (
    create_group_api,
    people,
    people_data,
    search,
    search_data,
    send,
)
from sqlalchemy import Engine

pytestmark = requires_postgres

MISSING = "00000000-0000-4000-8000-00000000ffff"


@pytest.fixture
def group(chat_app: ChatTestApp) -> tuple[str, str]:
    chat_app.users.put("dono", name="Ana")
    chat_app.users.put("u-2", name="Bruno")
    group_id = create_group_api(chat_app, "dono", "u-2")
    message_id = send(chat_app, group_id, "dono", "escala da semana")["id"]
    return group_id, message_id


@pytest.mark.parametrize(
    "params",
    [
        {"senderId": "dono"},
        {"createdFrom": "2000-01-01T00:00:00Z"},
        {"createdTo": "2999-01-01T00:00:00+00:00"},
        {"createdFrom": "2000-01-01T00:00:00-03:00", "createdTo": "2999-01-01T00:00:00Z"},
        {"q": "escala", "senderId": "dono"},
    ],
)
def test_cada_filtro_responde_a_pagina_do_contrato(
    chat_app: ChatTestApp, clean_engine: Engine, group: tuple[str, str], params: dict[str, str]
) -> None:
    assert [i["message"]["id"] for i in search_data(chat_app, "u-2", **params)["items"]] == [
        group[1]
    ]


def test_filtro_por_conversa(
    chat_app: ChatTestApp, clean_engine: Engine, group: tuple[str, str]
) -> None:
    data = search_data(chat_app, "u-2", conversationId=group[0])
    assert [item["message"]["id"] for item in data["items"]] == [group[1]]


def test_filtro_por_categoria(
    chat_app: ChatTestApp, clean_engine: Engine, group: tuple[str, str]
) -> None:
    category_id = new_category(chat_app, "u-2", "Escalas")
    assert set_categories(chat_app, group[0], group[1], "u-2", [category_id]).status_code == 204

    [item] = search_data(chat_app, "u-2", categoryId=category_id)["items"]
    assert item["message"]["viewerMarks"]["categories"] == [
        {"id": category_id, "name": "Escalas"}
    ]


def test_periodo_invertido_e_400_no_campo_created_to(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for created_to in ("2026-11-30T00:00:00Z", "2026-12-01T00:00:00Z"):
        error = assert_error(
            search(chat_app, "u-2", createdFrom="2026-12-01T00:00:00Z", createdTo=created_to),
            400,
            "VALIDATION_ERROR",
        )
        assert error["details"] == {"field": "createdTo"}


@pytest.mark.parametrize("owner", ["dono", None])
def test_categoria_de_outra_pessoa_ou_inexistente_e_404(
    chat_app: ChatTestApp, clean_engine: Engine, group: tuple[str, str], owner: str | None
) -> None:
    category_id = new_category(chat_app, owner, "Do dono") if owner else MISSING

    for params in ({"categoryId": category_id}, {"categoryId": category_id, "q": "escala"}):
        assert_error(search(chat_app, "u-2", **params), 404, "MESSAGE_CATEGORY_NOT_FOUND")
    assert_error(
        search(chat_app, "u-2", categoryId="nao-e-uuid"), 404, "MESSAGE_CATEGORY_NOT_FOUND"
    )


def test_list_search_people_responde_o_contrato(
    chat_app: ChatTestApp, clean_engine: Engine, group: tuple[str, str]
) -> None:
    data = people_data(chat_app, "u-2")
    assert [item["name"] for item in data["items"]] == ["Ana", "Bruno"]
    assert data["nextCursor"] is None

    first = people_data(chat_app, "u-2", limit=1)
    assert [item["id"] for item in first["items"]] == ["dono"]
    second = people_data(chat_app, "u-2", limit=1, cursor=first["nextCursor"])
    assert [item["id"] for item in second["items"]] == ["u-2"]
    assert second["nextCursor"] is None

    assert [i["id"] for i in people_data(chat_app, "u-2", search="BRU")["items"]] == ["u-2"]


@pytest.mark.parametrize(
    "params",
    [{"search": "a"}, {"limit": 0}, {"cursor": "invalido"}, {"outro": "1"}],
)
def test_list_search_people_parametros_invalidos_sao_400(
    chat_app: ChatTestApp, clean_engine: Engine, params: dict[str, object]
) -> None:
    assert_error(people(chat_app, "u-2", **params), 400, "VALIDATION_ERROR")


def test_list_search_people_sem_usuarios_e_503(
    chat_app: ChatTestApp, clean_engine: Engine, group: tuple[str, str]
) -> None:
    chat_app.users.down = True
    response = people(chat_app, "u-2")
    assert response.status_code == 503, response.text
