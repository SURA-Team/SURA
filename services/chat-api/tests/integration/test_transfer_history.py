"""Transferencia de propriedade no historico (SPEC-026, T035; cenario 2.3; pesquisa R5).

- `syncChatMember` com propriedade nova grava o destino
  (`conversation_history.target_property_id`) no `participantDeparted` do canal antigo;
- `toProperty` so aparece para o proprio transferido;
- ele le o canal antigo ate a transferencia, sem escrever (CHAT 26.10).

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

import uuid
from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_history import list_messages, seed_messages
from chat_realtime import now, unit_of_work
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine, text

from chat_api.application.member_sync_service import MemberSyncService
from chat_api.domain.member import MemberState, MemberStatus
from chat_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

pytestmark = requires_postgres

BASE = "/api/v1/chat/conversations"


def _sync(chat_app: ChatTestApp, user_id: str, property_id: str | None) -> None:
    chat_app.users.put(user_id, "active", property_id)
    MemberSyncService(PostgresUnitOfWork(chat_app.session_factory)).apply(
        user_id, MemberState(MemberStatus.ACTIVE, property_id, now()), None
    )


def _channel(engine: Engine, property_id: str) -> str:
    with unit_of_work(engine)() as repos:
        channel = repos.conversations.get_property_channel(property_id)
    assert channel is not None
    return channel.id


def _departures(chat_app: ChatTestApp, channel_id: str, user_id: str) -> list[dict[str, Any]]:
    response = chat_app.client.get(f"{BASE}/{channel_id}/history", headers=token(user_id))
    assert response.status_code == 200, response.text
    items = response.json()["data"]["items"]
    for item in items:
        assert_openapi_schema(item, "HistoryItem")
    return [item for item in items if item["action"] == "participantDeparted"]


def _prepare(chat_app: ChatTestApp, clean_engine: Engine) -> str:
    chat_app.structure.put_property("p-1")
    chat_app.structure.put_property("p-2")
    _sync(chat_app, "u-colega", "p-1")
    _sync(chat_app, "u-1", "p-1")
    old_channel = _channel(clean_engine, "p-1")
    seed_messages(clean_engine, old_channel, "u-colega", 3)
    _sync(chat_app, "u-1", "p-2")  # transferencia
    seed_messages(clean_engine, old_channel, "u-colega", 2)  # depois da transferencia
    return old_channel


def test_grava_o_destino_na_saida_por_transferencia(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    old_channel = _prepare(chat_app, clean_engine)

    with clean_engine.connect() as connection:
        rows = connection.execute(
            text(
                "SELECT reason, target_property_id FROM conversation_history"
                " WHERE conversation_id = CAST(:id AS uuid)"
                " AND action = 'participantDeparted' AND subject_user_id = 'u-1'"
            ),
            {"id": old_channel},
        ).all()
    assert [(row.reason, row.target_property_id) for row in rows] == [("transfer", "p-2")]


def test_cenario_2_3_to_property_so_para_o_proprio_transferido(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    old_channel = _prepare(chat_app, clean_engine)

    [own] = _departures(chat_app, old_channel, "u-1")
    assert own["subject"]["id"] == "u-1" and own["reason"] == "transfer"
    assert own["toProperty"] == {"id": "p-2", "name": "Hotel p-2", "status": "active"}

    [seen_by_colleague] = _departures(chat_app, old_channel, "u-colega")
    assert seen_by_colleague["subject"]["id"] == "u-1"
    assert "toProperty" not in seen_by_colleague


def test_cenario_2_3_sem_estrutura_o_destino_vai_so_com_o_identificador(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    old_channel = _prepare(chat_app, clean_engine)
    chat_app.structure.down = True

    [own] = _departures(chat_app, old_channel, "u-1")
    assert own["toProperty"] == {"id": "p-2"}


def test_transferencia_sem_propriedade_nova_fica_sem_destino(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.structure.put_property("p-1")
    _sync(chat_app, "u-1", "p-1")
    old_channel = _channel(clean_engine, "p-1")
    _sync(chat_app, "u-1", None)

    [own] = _departures(chat_app, old_channel, "u-1")
    assert own["reason"] == "transfer"
    assert "toProperty" not in own


def test_cenario_2_3_le_o_canal_antigo_ate_a_transferencia_sem_escrever(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    old_channel = _prepare(chat_app, clean_engine)

    response = list_messages(chat_app, old_channel, "u-1")
    assert response.status_code == 200, response.text
    # Entrou antes das 3 primeiras e saiu depois delas; as 2 seguintes nao aparecem.
    assert [m["seq"] for m in response.json()["data"]["items"]] == [1, 2, 3]

    detail = chat_app.client.get(f"{BASE}/{old_channel}", headers=token("u-1"))
    assert detail.status_code == 200, detail.text
    data = detail.json()["data"]
    assert_openapi_schema(data, "Conversation")
    assert data["viewer"]["leftReason"] == "transferred"
    assert data["viewer"]["canPublish"] is False
    assert data["lastSeq"] == 3

    send = chat_app.client.post(
        f"{BASE}/{old_channel}/messages",
        json={"clientMessageId": str(uuid.uuid4()), "body": "ainda aqui?"},
        headers=token("u-1"),
    )
    assert send.status_code == 404
    assert send.json()["error"]["code"] == "CONVERSATION_NOT_FOUND"
