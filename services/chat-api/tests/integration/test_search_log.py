"""Log tecnico da busca sem o texto buscado (SPEC-033, T047; pesquisa R8; plano, N7).

Faz buscas com valores marcados (texto, categoria, pessoa filtrada) e confere nos
registros de log capturados, de qualquer logger e de qualquer nivel, que nao aparecem o
texto buscado, o trecho devolvido, o nome da categoria nem o identificador da pessoa
filtrada. E que a linha da busca existe, com a correlacao, os filtros so como verdadeiro
ou falso, a quantidade e o tempo. Os registros sao capturados em `Logger.callHandlers`,
como no teste de dados sensiveis da SPEC-024. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator

import pytest
from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_saved import new_category, set_categories
from chat_search import create_group_api, people, search, search_data, send
from sqlalchemy import Engine

from chat_api.infrastructure.search_log import SEARCH_LOGGER_NAME

pytestmark = requires_postgres

SECRET_TEXT = "Segredosigiloso"
SECRET_CATEGORY = "Categoriasecreta"
FILTERED_PERSON = "pessoa-filtrada-xyz"


@pytest.fixture
def captured(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[logging.LogRecord]]:
    records: list[logging.LogRecord] = []
    original = logging.Logger.callHandlers

    def capture(self: logging.Logger, record: logging.LogRecord) -> None:
        records.append(record)
        original(self, record)

    monkeypatch.setattr(logging.Logger, "callHandlers", capture)
    disabled = [
        logger
        for logger in logging.Logger.manager.loggerDict.values()
        if isinstance(logger, logging.Logger) and logger.disabled
    ]
    for logger in disabled:
        logger.disabled = False
    previous = logging.root.level
    logging.root.setLevel(logging.DEBUG)
    yield records
    logging.root.setLevel(previous)
    for logger in disabled:
        logger.disabled = True


def test_log_da_busca_sem_texto_trecho_categoria_nem_pessoa(
    chat_app: ChatTestApp, clean_engine: Engine, captured: list[logging.LogRecord]
) -> None:
    chat_app.users.put(FILTERED_PERSON)
    group_id = create_group_api(chat_app, "dono", "u-2", FILTERED_PERSON)
    sent = send(chat_app, group_id, FILTERED_PERSON, f"{SECRET_TEXT} no cofre azul")
    category_id = new_category(chat_app, "u-2", SECRET_CATEGORY)
    assert set_categories(chat_app, group_id, sent["id"], "u-2", [category_id]).status_code == 204
    captured.clear()

    data = search_data(
        chat_app,
        "u-2",
        q=SECRET_TEXT.lower(),
        senderId=FILTERED_PERSON,
        categoryId=category_id,
    )
    assert data["items"][0]["excerpt"] == f"{SECRET_TEXT} no cofre azul"
    assert search(chat_app, "u-2", q="cofre azul").status_code == 200
    assert search(chat_app, "u-2", q="x").status_code == 400
    assert people(chat_app, "u-2", search="pessoa-filtrada").status_code == 200

    text = "\n".join(
        f"{record.name} {record.getMessage()} {record.args!r}" for record in captured
    ).casefold()
    for secret in (SECRET_TEXT, "cofre azul", SECRET_CATEGORY, FILTERED_PERSON):
        assert secret.casefold() not in text, secret

    lines = [
        json.loads(record.getMessage())
        for record in captured
        if record.name == SEARCH_LOGGER_NAME
    ]
    first = next(line for line in lines if line["action"] == "searchMessages")
    assert first["hasText"] is True
    assert first["filters"] == {
        "sender": True,
        "createdFrom": False,
        "createdTo": False,
        "conversation": False,
        "category": True,
        "cursor": False,
    }
    assert first["resultCount"] == 1
    assert isinstance(first["elapsedMs"], int)
    assert first["correlationId"]
    assert any(line["action"] == "listSearchPeople" for line in lines)
