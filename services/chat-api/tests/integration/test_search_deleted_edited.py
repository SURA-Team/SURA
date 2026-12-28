"""Busca no historico: mensagem apagada, editada e expurgada (SPEC-033, T025).

- 2.3: a mensagem apagada pelo autor ou removida pela moderacao nao aparece, nem por
  palavra nem so pelos filtros (o indice parcial a ignora; SPEC-031);
- 2.4: a palavra que so existia na versao anterior de uma mensagem editada nao a acha; a
  palavra nova acha, com o trecho do texto atual (ADR-059, item 6);
- DEC-007 q1: a mensagem expurgada pelo prazo (5 anos) nao aparece (ADR-059, item 3).

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_edit import delete, edit
from chat_realtime import unit_of_work
from chat_search import create_group_api, found_ids, search_data, send
from sqlalchemy import Engine, text

from chat_api.application.message_purge import MessagePurge

pytestmark = requires_postgres


def test_cenario_2_3_apagada_pelo_autor_nao_aparece(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = create_group_api(chat_app, "dono", "u-2")
    kept = send(chat_app, group_id, "dono", "escala da semana")
    gone = send(chat_app, group_id, "dono", "escala antiga")

    response = delete(chat_app, group_id, gone["id"], "dono")
    assert response.status_code in (200, 204), response.text

    assert found_ids(chat_app, "u-2", q="escala") == [kept["id"]]
    assert found_ids(chat_app, "u-2", q="antiga") == []
    assert found_ids(chat_app, "u-2", conversationId=group_id) == [kept["id"]]


def test_cenario_2_3_removida_pela_moderacao_nao_aparece(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = create_group_api(chat_app, "dono", "u-2")
    removed = send(chat_app, group_id, "u-2", "texto ofensivo")
    # A remocao pela moderacao grava as mesmas colunas da exclusao logica (SPEC-031).
    with clean_engine.begin() as connection:
        connection.execute(
            text(
                "UPDATE messages SET deleted_at = clock_timestamp(),"
                " deleted_by_user_id = 'moderador', deletion_reason = 'moderation'"
                " WHERE id = :id"
            ),
            {"id": removed["id"]},
        )

    for user_id in ("dono", "u-2"):
        assert found_ids(chat_app, user_id, q="ofensivo") == []
        assert found_ids(chat_app, user_id, senderId="u-2") == []


def test_cenario_2_4_palavra_so_da_versao_anterior_nao_acha(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = create_group_api(chat_app, "dono", "u-2")
    sent = send(chat_app, group_id, "dono", "A senha do cofre e 1234")

    response = edit(chat_app, group_id, sent["id"], "dono", body="Reuniao as **dez**")
    assert response.status_code == 200, response.text

    assert found_ids(chat_app, "u-2", q="senha") == []
    assert found_ids(chat_app, "u-2", q="1234") == []
    data = search_data(chat_app, "u-2", q="reuniao")
    [item] = data["items"]
    assert item["message"]["id"] == sent["id"]
    assert item["excerpt"] == "Reuniao as dez"
    assert "senha" not in item["message"]["body"]


def test_mensagem_expurgada_pelo_prazo_nao_aparece(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = create_group_api(chat_app, "dono", "u-2")
    old = send(chat_app, group_id, "dono", "escala de 2020")
    recent = send(chat_app, group_id, "dono", "escala de agora")
    with clean_engine.begin() as connection:
        connection.execute(
            text(
                "UPDATE messages SET created_at = now() - make_interval(months => 61)"
                " WHERE id = :id"
            ),
            {"id": old["id"]},
        )
    assert set(found_ids(chat_app, "u-2", q="escala")) == {old["id"], recent["id"]}

    report = MessagePurge(
        unit_of_work(clean_engine), retention_months=60, batch_size=10, extensions=()
    ).run()
    assert report.deleted == 1

    assert found_ids(chat_app, "u-2", q="escala") == [recent["id"]]
