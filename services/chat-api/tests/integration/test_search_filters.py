"""Filtros da busca no historico (SPEC-033, T034; cenarios 3.1 a 3.4).

- 3.1: por pessoa, so as mensagens enviadas por ela;
- 3.2: por periodo, com `createdFrom` inclusivo e `createdTo` exclusivo, em UTC;
- 3.3: por conversa, de qualquer tipo (1 pra 1, grupo e canal);
- 3.4: por categoria pessoal, so as marcadas pela propria pessoa, tambem recortadas pelo
  periodo de participacao.

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from datetime import UTC, datetime

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_saved import new_category, set_categories
from chat_search import (
    BASE,
    create_group_api,
    found_ids,
    leave,
    send,
    set_created_at,
)
from sqlalchemy import Engine

pytestmark = requires_postgres

CREATE = "chat.channels.create"
MANAGE = "chat.channels.manage"


def test_cenario_3_1_filtro_por_pessoa(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id = create_group_api(chat_app, "gerente", "u-2", "u-3")
    by_manager = send(chat_app, group_id, "gerente", "escala de sabado")
    send(chat_app, group_id, "u-3", "escala de domingo")

    assert found_ids(chat_app, "u-2", q="escala", senderId="gerente") == [by_manager["id"]]
    assert found_ids(chat_app, "u-2", senderId="gerente") == [by_manager["id"]]
    assert found_ids(chat_app, "u-2", senderId="ninguem") == []


def test_cenario_3_2_filtro_por_periodo_com_fim_exclusivo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = create_group_api(chat_app, "dono", "u-2")
    days = {}
    for day in (1, 2, 3):
        message = send(chat_app, group_id, "dono", f"escala dia {day}")
        set_created_at(clean_engine, message["id"], datetime(2026, 12, day, 3, 0, tzinfo=UTC))
        days[day] = message["id"]
    # Exatamente no limite.
    edge = send(chat_app, group_id, "dono", "escala no limite")
    set_created_at(clean_engine, edge["id"], datetime(2026, 12, 3, 3, 0, tzinfo=UTC))

    week = found_ids(
        chat_app,
        "u-2",
        q="escala",
        createdFrom="2026-12-02T03:00:00Z",
        createdTo="2026-12-03T03:00:00Z",
    )
    assert week == [days[2]]
    # O dia local de Brasilia (UTC-3), enviado em UTC pelo aplicativo (plano, N8).
    local_day = found_ids(
        chat_app,
        "u-2",
        createdFrom="2026-12-03T00:00:00-03:00",
        createdTo="2026-12-04T00:00:00-03:00",
    )
    assert set(local_day) == {days[3], edge["id"]}
    assert set(found_ids(chat_app, "u-2", createdTo="2026-12-02T03:00:00Z")) == {days[1]}


def test_cenario_3_3_filtro_por_conversa_de_qualquer_tipo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2"):
        chat_app.users.put(user_id)
    group_id = create_group_api(chat_app, "dono", "u-2")
    direct = chat_app.client.post(
        f"{BASE}/direct-conversations", json={"userId": "u-2"}, headers=token("dono")
    )
    assert direct.status_code in (200, 201), direct.text
    direct_id = direct.json()["data"]["id"]
    channel = chat_app.client.post(
        f"{BASE}/channels",
        json={"name": "Avisos", "participantIds": ["u-2"]},
        headers=token("dono", CREATE, MANAGE),
    )
    assert channel.status_code == 201, channel.text
    channel_id = channel.json()["data"]["id"]

    ids = {
        group_id: send(chat_app, group_id, "dono", "aviso no grupo")["id"],
        direct_id: send(chat_app, direct_id, "dono", "aviso direto")["id"],
    }
    response = chat_app.client.post(
        f"{BASE}/conversations/{channel_id}/messages",
        json={"clientMessageId": "8f7c2a52-4b7e-4a3f-9d6a-1f9c3b2e7a10", "body": "aviso no canal"},
        headers=token("dono", MANAGE),
    )
    assert response.status_code == 201, response.text
    ids[channel_id] = response.json()["data"]["id"]

    for conversation_id, message_id in ids.items():
        assert found_ids(chat_app, "dono", q="aviso", conversationId=conversation_id) == [
            message_id
        ]


def test_cenario_3_4_filtro_por_categoria_pessoal_e_periodo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = create_group_api(chat_app, "dono", "u-2", "u-3")
    marked = send(chat_app, group_id, "dono", "escala importante")
    other = send(chat_app, group_id, "dono", "escala comum")
    mine = new_category(chat_app, "u-2", "Importantes")
    theirs = new_category(chat_app, "u-3", "Importantes")
    assert set_categories(chat_app, group_id, marked["id"], "u-2", [mine]).status_code == 204
    assert set_categories(chat_app, group_id, other["id"], "u-3", [theirs]).status_code == 204

    assert found_ids(chat_app, "u-2", categoryId=mine) == [marked["id"]]
    assert found_ids(chat_app, "u-2", q="escala", categoryId=mine) == [marked["id"]]
    assert found_ids(chat_app, "u-2", q="comum", categoryId=mine) == []
    assert found_ids(chat_app, "u-3", categoryId=theirs) == [other["id"]]

    # A marcacao feita enquanto participava continua achavel depois da saida (R4).
    leave(chat_app, group_id, "u-2")
    assert found_ids(chat_app, "u-2", categoryId=mine) == [marked["id"]]
