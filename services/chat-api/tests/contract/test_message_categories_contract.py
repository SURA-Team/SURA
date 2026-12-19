"""Categorias pessoais contra o Contrato OpenAPI de Chat (SPEC-034, T055; cenarios 3.1 a
3.6).

`createMessageCategory` 201, 400 e 409; `renameMessageCategory` 200, com as mensagens no
nome novo; `deleteMessageCategory` 204; `listMessageCategories` com `messagesCount` e
`maxCategories`; `setMessageCategories` 204, 400 e 404; `listCategoryMessages` com
`totalCount` e cursor. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_pins import assert_error, send
from chat_realtime import add_member, create_group
from chat_saved import (
    CATEGORIES,
    category_mark_rows,
    category_messages,
    category_messages_data,
    category_rows,
    create_category,
    delete_category,
    list_categories,
    new_category,
    rename_category,
    set_categories,
)
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

pytestmark = requires_postgres


def _group(chat_app: ChatTestApp, engine: Engine) -> tuple[str, list[str]]:
    """Grupo do `dono` com `u-2`, e duas mensagens."""

    for user_id in ("dono", "u-2", "u-9"):
        chat_app.users.put(user_id)
    group_id = create_group(engine, "dono", "u-2", name="Recepção")
    ids = [
        send(chat_app, group_id, "dono", body="Escala da semana")["id"],
        send(chat_app, group_id, "u-2", body="Escala do feriado")["id"],
    ]
    return group_id, ids


def _category(response: Any, status: int) -> dict[str, Any]:
    assert response.status_code == status, response.text
    body = response.json()
    assert_openapi_schema(body, "MessageCategoryEnvelope")
    return body["data"]


def _list(chat_app: ChatTestApp, user_id: str) -> dict[str, Any]:
    response = list_categories(chat_app, user_id)
    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body) == {"success", "data"} and body["success"] is True
    data = body["data"]
    assert set(data) == {"items", "maxCategories"}
    assert data["maxCategories"] == 20
    for item in data["items"]:
        assert_openapi_schema(item, "MessageCategory")
    return data


def _page(response: Any) -> dict[str, Any]:
    assert response.status_code == 200, response.text
    body = response.json()
    data = body["data"]
    # O `jsonschema` nao entende o `nullable: true` do OpenAPI 3.0: a ultima pagina e
    # conferida com um cursor no lugar do `null`.
    checked = {**body, "data": {**data, "nextCursor": data["nextCursor"] or "fim"}}
    assert_openapi_schema(checked, "SavedMessagePage")
    return data


def test_cenario_3_1_criar_responde_201_e_lista_so_para_o_dono(
    chat_app: ChatTestApp,
) -> None:
    assert _list(chat_app, "dono")["items"] == []

    created = _category(create_category(chat_app, "dono", "  Escalas  "), 201)

    assert created["name"] == "Escalas"
    assert created["messagesCount"] == 0
    assert [item["id"] for item in _list(chat_app, "dono")["items"]] == [created["id"]]
    assert _list(chat_app, "u-2")["items"] == []


def test_lista_da_mais_antiga_para_a_mais_nova_com_a_contagem(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)
    escalas = new_category(chat_app, "dono", "Escalas")
    fornecedores = new_category(chat_app, "dono", "Fornecedores")
    for message_id in ids:
        assert set_categories(chat_app, group_id, message_id, "dono", [escalas]).status_code == 204

    items = _list(chat_app, "dono")["items"]

    assert [(item["id"], item["messagesCount"]) for item in items] == [
        (escalas, 2),
        (fornecedores, 0),
    ]


@pytest.mark.parametrize("name", ["", "   ", "a" * 41, "Escalas\nda semana", "\tEscalas"])
def test_nome_vazio_longo_ou_com_controle_responde_400(chat_app: ChatTestApp, name: str) -> None:
    response = create_category(chat_app, "dono", name)

    error = assert_error(response, 400, "VALIDATION_ERROR")
    assert_openapi_schema(response.json(), "Error")
    assert error["details"]["field"] == "name"
    # O nome recebido nao volta na resposta.
    if name.strip():
        assert name not in response.text


def test_nome_com_40_caracteres_e_aceito(chat_app: ChatTestApp) -> None:
    assert _category(create_category(chat_app, "dono", "é" * 40), 201)["name"] == "é" * 40


@pytest.mark.parametrize("body", [{}, {"name": "Escalas", "cor": "azul"}, {"name": 3}])
def test_corpo_fora_do_contrato_responde_400(
    chat_app: ChatTestApp, body: dict[str, Any]
) -> None:
    response = chat_app.client.post(CATEGORIES, json=body, headers=token("dono"))

    assert_error(response, 400, "VALIDATION_ERROR")


def test_cenario_3_5_nome_repetido_com_outra_caixa_responde_409(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    new_category(chat_app, "dono", "Escalas")

    for name in ("escalas", "ESCALAS", " Escalas "):
        response = create_category(chat_app, "dono", name)
        assert_error(response, 409, "MESSAGE_CATEGORY_NAME_TAKEN")
        assert_openapi_schema(response.json(), "Error")
    assert category_rows(clean_engine) == 1
    # O mesmo nome e de cada pessoa: outra pessoa cria o seu.
    assert create_category(chat_app, "u-2", "Escalas").status_code == 201


def test_cenario_3_6_a_21a_categoria_responde_409(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for number in range(20):
        new_category(chat_app, "dono", f"Categoria {number}")

    response = create_category(chat_app, "dono", "Mais uma")

    assert_error(response, 409, "MESSAGE_CATEGORY_LIMIT_REACHED")
    assert_openapi_schema(response.json(), "Error")
    assert category_rows(clean_engine) == 20
    assert len(_list(chat_app, "dono")["items"]) == 20


def test_cenario_3_3_renomear_responde_200_e_as_mensagens_ficam_com_o_nome_novo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)
    category_id = new_category(chat_app, "dono", "Escalas")
    set_categories(chat_app, group_id, ids[0], "dono", [category_id])

    renamed = _category(rename_category(chat_app, "dono", category_id, "Escalas da semana"), 200)

    assert (renamed["id"], renamed["name"], renamed["messagesCount"]) == (
        category_id,
        "Escalas da semana",
        1,
    )
    [item] = category_messages_data(chat_app, "dono", category_id)["items"]
    assert item["message"]["viewerMarks"]["categories"] == [
        {"id": category_id, "name": "Escalas da semana"}
    ]


def test_renomear_para_o_mesmo_nome_ou_outra_caixa_e_aceito(chat_app: ChatTestApp) -> None:
    category_id = new_category(chat_app, "dono", "Escalas")

    assert _category(rename_category(chat_app, "dono", category_id, "Escalas"), 200)
    assert _category(rename_category(chat_app, "dono", category_id, "ESCALAS"), 200)["name"] == (
        "ESCALAS"
    )


def test_renomear_para_o_nome_de_outra_categoria_responde_409(chat_app: ChatTestApp) -> None:
    new_category(chat_app, "dono", "Escalas")
    other = new_category(chat_app, "dono", "Fornecedores")

    response = rename_category(chat_app, "dono", other, "escalas")

    assert_error(response, 409, "MESSAGE_CATEGORY_NAME_TAKEN")
    assert [item["name"] for item in _list(chat_app, "dono")["items"]] == [
        "Escalas",
        "Fornecedores",
    ]


def test_renomear_com_nome_invalido_responde_400(chat_app: ChatTestApp) -> None:
    category_id = new_category(chat_app, "dono", "Escalas")

    error = assert_error(rename_category(chat_app, "dono", category_id, "  "), 400, "VALIDATION_ERROR")

    assert error["details"]["field"] == "name"


def test_cenario_3_4_excluir_responde_204_e_nao_apaga_mensagens(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)
    category_id = new_category(chat_app, "dono", "Escalas")
    set_categories(chat_app, group_id, ids[0], "dono", [category_id])

    response = delete_category(chat_app, "dono", category_id)

    assert response.status_code == 204
    assert response.content == b""
    assert _list(chat_app, "dono")["items"] == []
    assert category_mark_rows(clean_engine) == 0
    messages = chat_app.client.get(
        f"/api/v1/chat/conversations/{group_id}/messages", headers=token("dono")
    ).json()["data"]["items"]
    assert {message["id"] for message in messages} == set(ids)
    assert all(message["viewerMarks"]["categories"] == [] for message in messages)


@pytest.mark.parametrize("category_id", [str(uuid.uuid4()), "cat-1"])
def test_categoria_inexistente_responde_404(chat_app: ChatTestApp, category_id: str) -> None:
    for response in (
        rename_category(chat_app, "dono", category_id, "Escalas"),
        delete_category(chat_app, "dono", category_id),
        category_messages(chat_app, "dono", category_id),
    ):
        assert_error(response, 404, "MESSAGE_CATEGORY_NOT_FOUND")
        assert_openapi_schema(response.json(), "Error")


def test_cenario_3_2_categorizar_responde_204_e_a_mensagem_aparece_em_cada_categoria(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)
    escalas = new_category(chat_app, "dono", "Escalas")
    feriados = new_category(chat_app, "dono", "Feriados")

    response = set_categories(chat_app, group_id, ids[1], "dono", [feriados, escalas])

    assert response.status_code == 204
    assert response.content == b""
    for category_id in (escalas, feriados):
        data = _page(category_messages(chat_app, "dono", category_id))
        [item] = data["items"]
        assert item["message"]["id"] == ids[1]
        # Da categoria mais antiga para a mais nova, como a lista.
        assert item["message"]["viewerMarks"] == {
            "favorite": False,
            "categories": [
                {"id": escalas, "name": "Escalas"},
                {"id": feriados, "name": "Feriados"},
            ],
        }
        assert item["conversation"] == {"id": group_id, "type": "group", "name": "Recepção"}
        assert (data["totalCount"], data["nextCursor"]) == (1, None)


def test_categorizar_substitui_o_conjunto_e_lista_vazia_tira_de_todas(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)
    escalas = new_category(chat_app, "dono", "Escalas")
    feriados = new_category(chat_app, "dono", "Feriados")
    set_categories(chat_app, group_id, ids[0], "dono", [escalas])

    assert set_categories(chat_app, group_id, ids[0], "dono", [feriados]).status_code == 204
    assert category_messages_data(chat_app, "dono", escalas)["totalCount"] == 0
    assert category_messages_data(chat_app, "dono", feriados)["totalCount"] == 1

    assert set_categories(chat_app, group_id, ids[0], "dono", []).status_code == 204
    assert category_mark_rows(clean_engine) == 0


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"categoryIds": "cat-1"},
        {"categoryIds": ["cat-1", "cat-1"]},
        {"categoryIds": [f"cat-{n}" for n in range(21)]},
        {"categoryIds": [""]},
        {"categoryIds": [], "extra": True},
    ],
)
def test_categorizar_com_corpo_fora_do_contrato_responde_400(
    chat_app: ChatTestApp, clean_engine: Engine, body: dict[str, Any]
) -> None:
    group_id, ids = _group(chat_app, clean_engine)

    response = chat_app.client.put(
        f"/api/v1/chat/conversations/{group_id}/messages/{ids[0]}/categories",
        json=body,
        headers=token("dono"),
    )

    error = assert_error(response, 400, "VALIDATION_ERROR")
    assert_openapi_schema(response.json(), "Error")
    if "categoryIds" in body and "extra" not in body:
        assert error["details"]["field"] == "categoryIds"


def test_categorizar_com_categoria_inexistente_responde_404_sem_mudar_nada(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)
    escalas = new_category(chat_app, "dono", "Escalas")
    set_categories(chat_app, group_id, ids[0], "dono", [escalas])

    for missing in (str(uuid.uuid4()), "cat-1"):
        response = set_categories(chat_app, group_id, ids[0], "dono", [missing])
        assert_error(response, 404, "MESSAGE_CATEGORY_NOT_FOUND")
        assert_openapi_schema(response.json(), "Error")
    # A marcacao que havia continua.
    assert category_messages_data(chat_app, "dono", escalas)["totalCount"] == 1


def test_categorizar_conversa_que_a_pessoa_nao_ve_responde_404(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)
    category_id = new_category(chat_app, "u-9", "Escalas")

    for conversation_id in (group_id, str(uuid.uuid4()), "conv-1"):
        response = set_categories(chat_app, conversation_id, ids[0], "u-9", [category_id])
        assert_error(response, 404, "CONVERSATION_NOT_FOUND")
        assert_openapi_schema(response.json(), "Error")
    assert category_mark_rows(clean_engine) == 0


def test_categorizar_mensagem_que_a_pessoa_nao_le_responde_404(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)
    other_group = create_group(clean_engine, "dono", "u-2")
    elsewhere = send(chat_app, other_group, "dono")["id"]
    chat_app.users.put("u-3")
    add_member(clean_engine, group_id, "u-3")
    own = new_category(chat_app, "dono", "Escalas")
    newcomer = new_category(chat_app, "u-3", "Escalas")

    for message_id, user_id, category_id in (
        (str(uuid.uuid4()), "dono", own),  # inexistente
        ("msg-1", "dono", own),  # identificador que nao e de mensagem
        (elsewhere, "dono", own),  # de outra conversa
        (ids[0], "u-3", newcomer),  # anterior a entrada (DEC-017 q3)
    ):
        response = set_categories(chat_app, group_id, message_id, user_id, [category_id])
        assert_error(response, 404, "MESSAGE_NOT_FOUND")
        assert_openapi_schema(response.json(), "Error")
    assert category_mark_rows(clean_engine) == 0


def test_lista_da_categoria_com_cursor_e_total(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)
    third = send(chat_app, group_id, "u-2", body="Escala do mês")["id"]
    category_id = new_category(chat_app, "dono", "Escalas")
    for message_id in (*ids, third):
        set_categories(chat_app, group_id, message_id, "dono", [category_id])

    first = _page(category_messages(chat_app, "dono", category_id, limit=2))
    second = _page(
        category_messages(chat_app, "dono", category_id, limit=2, cursor=first["nextCursor"])
    )

    assert [item["message"]["id"] for item in first["items"]] == [third, ids[1]]
    assert [item["message"]["id"] for item in second["items"]] == [ids[0]]
    assert first["nextCursor"] is not None and second["nextCursor"] is None
    assert first["totalCount"] == second["totalCount"] == 3


@pytest.mark.parametrize(
    "params", [{"limit": "0"}, {"limit": "101"}, {"cursor": "nao-e-cursor"}, {"pagina": "1"}]
)
def test_lista_da_categoria_com_consulta_fora_do_contrato_responde_400(
    chat_app: ChatTestApp, params: dict[str, str]
) -> None:
    category_id = new_category(chat_app, "dono", "Escalas")

    response = category_messages(chat_app, "dono", category_id, **params)

    assert_error(response, 400, "VALIDATION_ERROR")
    assert_openapi_schema(response.json(), "Error")


def test_lista_de_categorias_sem_parametro_de_consulta(chat_app: ChatTestApp) -> None:
    response = chat_app.client.get(CATEGORIES, params={"limit": "2"}, headers=token("dono"))

    assert_error(response, 400, "VALIDATION_ERROR")


def test_sem_token_responde_401(chat_app: ChatTestApp) -> None:
    category = f"{CATEGORIES}/{uuid.uuid4()}"
    message = f"/api/v1/chat/conversations/{uuid.uuid4()}/messages/{uuid.uuid4()}/categories"

    for response in (
        chat_app.client.get(CATEGORIES),
        chat_app.client.post(CATEGORIES, json={"name": "Escalas"}),
        chat_app.client.patch(category, json={"name": "Escalas"}),
        chat_app.client.delete(category),
        chat_app.client.get(f"{category}/messages"),
        chat_app.client.put(message, json={"categoryIds": []}),
    ):
        assert response.status_code == 401
