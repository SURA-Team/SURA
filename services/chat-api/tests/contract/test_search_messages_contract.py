"""`searchMessages` contra o Contrato OpenAPI de Chat (SPEC-033, T012; historia 1).

O resultado traz a mensagem com `viewerMarks`, autor, conversa, data e o trecho; a pagina
vazia e a com cursor seguem `MessageSearchPage`; `q` de uma letra, ou so de simbolos, e
sem `q` nem filtro respondem 400 `VALIDATION_ERROR` no campo `q`, sem ecoar o valor.
Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import pytest
from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_pins import assert_error
from chat_search import create_group_api, search, search_data, send
from sqlalchemy import Engine

pytestmark = requires_postgres


def test_resultado_tem_trecho_autor_conversa_e_data(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("dono", name="Gerente Ana")
    group_id = create_group_api(chat_app, "dono", "u-2", name="Recepção")
    sent = send(chat_app, group_id, "dono", "A **chave** do Depósito fica na gaveta")

    data = search_data(chat_app, "u-2", q="deposito")

    [item] = data["items"]
    assert item["message"]["id"] == sent["id"]
    assert item["message"]["author"]["name"] == "Gerente Ana"
    assert item["message"]["createdAt"] == sent["createdAt"]
    assert item["message"]["seq"] == sent["seq"]
    assert item["message"]["viewerMarks"] == {"favorite": False, "categories": []}
    assert item["conversation"] == {"id": group_id, "type": "group", "name": "Recepção"}
    assert item["excerpt"] == "A chave do Depósito fica na gaveta"
    assert "requestStatus" not in item
    # A mensagem de outro autor vem sem `clientMessageId`.
    assert "clientMessageId" not in item["message"]
    assert data["nextCursor"] is None


def test_pagina_vazia(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id = create_group_api(chat_app, "dono", "u-2")
    send(chat_app, group_id, "dono", "Bom dia")

    assert search_data(chat_app, "u-2", q="inexistente") == {"items": [], "nextCursor": None}


def test_pagina_com_cursor(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id = create_group_api(chat_app, "dono", "u-2")
    for index in range(3):
        send(chat_app, group_id, "dono", f"escala {index}")

    first = search_data(chat_app, "u-2", q="escala", limit=2)
    assert len(first["items"]) == 2
    assert isinstance(first["nextCursor"], str)
    second = search_data(chat_app, "u-2", q="escala", limit=2, cursor=first["nextCursor"])
    assert len(second["items"]) == 1
    assert second["nextCursor"] is None


@pytest.mark.parametrize("q", [" a", "!!", "@ #"])
def test_q_de_uma_letra_ou_so_simbolos_e_400_no_campo_q(
    chat_app: ChatTestApp, clean_engine: Engine, q: str
) -> None:
    error = assert_error(search(chat_app, "u-2", q=q), 400, "VALIDATION_ERROR")
    # So o campo, nunca o valor recebido (ADR-011).
    assert error["details"] == {"field": "q"}


def test_q_de_um_caractere_e_400_pelo_esquema(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    error = assert_error(search(chat_app, "u-2", q="a"), 400, "VALIDATION_ERROR")
    assert error["details"] == {"field": "q"}


def test_sem_q_e_sem_filtro_e_400_no_campo_q(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    error = assert_error(search(chat_app, "u-2"), 400, "VALIDATION_ERROR")
    assert error["details"] == {"field": "q"}


@pytest.mark.parametrize(
    "params",
    [
        {"q": "x" * 101},
        {"q": "ok", "limit": 101},
        {"q": "ok", "cursor": "nao-e-cursor"},
        {"q": "ok", "desconhecido": "1"},
        {"q": "ok", "createdFrom": "2026-12-01T00:00:00"},  # sem fuso
    ],
)
def test_parametros_invalidos_sao_400(
    chat_app: ChatTestApp, clean_engine: Engine, params: dict[str, object]
) -> None:
    assert_error(search(chat_app, "u-2", **params), 400, "VALIDATION_ERROR")


def test_sem_token_e_401(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    response = chat_app.client.get("/api/v1/chat/search/messages", params={"q": "ok"})
    assert response.status_code == 401
