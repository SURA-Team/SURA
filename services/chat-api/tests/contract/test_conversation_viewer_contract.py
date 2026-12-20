"""Contrato de `viewer.joinedAt` e `viewer.lastReadSeq` em `getConversation` e
`listConversations` (SPEC-026, T016; cenario 1.2; decisao D4 do plano).

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_history import seed_messages
from chat_realtime import add_member, create_group, unit_of_work
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

pytestmark = requires_postgres

LIST = "/api/v1/chat/conversations"


def _seed(chat_app: ChatTestApp) -> None:
    for user_id in ("u-1", "u-2", "u-3"):
        chat_app.users.put(user_id)


def _summary(chat_app: ChatTestApp, conversation_id: str, user_id: str) -> dict[str, Any]:
    response = chat_app.client.get(LIST, headers=token(user_id))
    assert response.status_code == 200
    [item] = [i for i in response.json()["data"]["items"] if i["id"] == conversation_id]
    assert_openapi_schema(item, "ConversationSummary")
    return item


def _detail(chat_app: ChatTestApp, conversation_id: str, user_id: str) -> dict[str, Any]:
    response = chat_app.client.get(f"{LIST}/{conversation_id}", headers=token(user_id))
    assert response.status_code == 200
    assert_openapi_schema(response.json()["data"], "Conversation")
    return response.json()["data"]


def _joined_at(engine: Engine, conversation_id: str, user_id: str) -> datetime:
    with unit_of_work(engine)() as repos:
        participation = repos.conversations.get_current_participation(conversation_id, user_id)
    assert participation is not None
    return participation.joined_at


def _parse(value: str) -> datetime:
    assert value.endswith("Z")
    return datetime.fromisoformat(value)


def test_cenario_1_2_viewer_traz_a_entrada_e_o_ultimo_visto(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    _seed(chat_app)
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    seed_messages(clean_engine, conversation_id, "u-1", 5)
    read = chat_app.client.post(
        f"{LIST}/{conversation_id}/read", json={"lastReadSeq": 2}, headers=token("u-2")
    )
    assert read.status_code == 204

    for view in (
        _summary(chat_app, conversation_id, "u-2"),
        _detail(chat_app, conversation_id, "u-2"),
    ):
        viewer = view["viewer"]
        assert viewer["lastReadSeq"] == 2
        assert _parse(viewer["joinedAt"]) == _joined_at(clean_engine, conversation_id, "u-2")
        # So para quem nao participa mais (T044).
        assert "leftAt" not in viewer and "leftReason" not in viewer
        # O aparelho abre em `aroundSeq = lastReadSeq + 1` e conta `lastSeq - lastReadSeq`.
        assert view["hasUnread"] is True
        assert view["lastSeq"] - viewer["lastReadSeq"] == 3


def test_quem_entra_depois_comeca_lido_ate_a_entrada(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    _seed(chat_app)
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    seed_messages(clean_engine, conversation_id, "u-1", 4)
    add_member(clean_engine, conversation_id, "u-3")

    founder = _detail(chat_app, conversation_id, "u-2")["viewer"]
    newcomer = _detail(chat_app, conversation_id, "u-3")
    summary = _summary(chat_app, conversation_id, "u-3")

    assert founder["lastReadSeq"] == 0
    # A entrada posterior ao comeco e o que o aplicativo usa no aviso do CHAT 26.07.
    assert _parse(newcomer["viewer"]["joinedAt"]) > _parse(founder["joinedAt"])
    assert newcomer["viewer"]["lastReadSeq"] == 4
    assert newcomer["hasUnread"] is False
    assert summary["viewer"]["lastReadSeq"] == 4
    assert summary["viewer"]["joinedAt"] == newcomer["viewer"]["joinedAt"]
