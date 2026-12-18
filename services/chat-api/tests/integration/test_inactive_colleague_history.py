"""Conversa 1 pra 1 com colega inativado (SPEC-026, T036; cenario 2.4; DEC-007 q2).

O colaborador continua lendo todo o historico, com `counterpart.status` `inactive` e a
conversa so leitura. A inativacao nao encerra o periodo na conversa 1 pra 1.

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_history import list_messages, seed_messages
from chat_realtime import now
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

from chat_api.application.member_sync_service import MemberSyncService
from chat_api.domain.member import MemberState, MemberStatus
from chat_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

pytestmark = requires_postgres

BASE = "/api/v1/chat/conversations"


def test_cenario_2_4_le_todo_o_historico_com_o_colega_inativado(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-1", "u-2"):
        chat_app.users.put(user_id, "active")
    response = chat_app.client.post(
        "/api/v1/chat/direct-conversations", json={"userId": "u-2"}, headers=token("u-1")
    )
    assert response.status_code == 201, response.text
    conversation_id = response.json()["data"]["id"]
    seed_messages(clean_engine, conversation_id, "u-1", 60)
    seed_messages(clean_engine, conversation_id, "u-2", 60)

    chat_app.users.put("u-2", "inactive")
    MemberSyncService(PostgresUnitOfWork(chat_app.session_factory)).apply(
        "u-2", MemberState(MemberStatus.INACTIVE, None, now()), None
    )

    # Rola o historico inteiro, do fim ao comeco.
    seqs: list[int] = []
    page = list_messages(chat_app, conversation_id, "u-1", limit=100).json()["data"]
    seqs = [m["seq"] for m in page["items"]]
    while page["hasMoreBefore"]:
        page = list_messages(
            chat_app, conversation_id, "u-1", beforeSeq=seqs[0], limit=100
        ).json()["data"]
        seqs = [m["seq"] for m in page["items"]] + seqs
    assert seqs == list(range(1, 121))

    detail = chat_app.client.get(f"{BASE}/{conversation_id}", headers=token("u-1"))
    assert detail.status_code == 200, detail.text
    data = detail.json()["data"]
    assert_openapi_schema(data, "Conversation")
    assert data["counterpart"]["status"] == "inactive"
    assert data["readOnly"] is True
    assert data["viewer"]["canPublish"] is False
    # Continua participando: nao e a leitura de quem saiu.
    assert "leftAt" not in data["viewer"]
    assert data["lastSeq"] == 120 and data["lastMessage"]["seq"] == 120

    history = chat_app.client.get(f"{BASE}/{conversation_id}/history", headers=token("u-1"))
    assert history.status_code == 200, history.text
