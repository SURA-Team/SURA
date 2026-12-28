"""Conversa de que a pessoa saiu na lista (SPEC-026, T047; cenario 2.7; DEC-086 q1; D9).

A ordem, o `lastActivityAt` e o cursor de `listConversations` nao revelam atividade
posterior a saida: a conversa fica na posicao da ultima mensagem visivel ou, sem ela, do
fim do ultimo periodo. Quando a pessoa entra de novo, a conversa volta a regra de quem
participa.

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_history import seed_messages
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

pytestmark = requires_postgres

BASE = "/api/v1/chat/conversations"


def _group(chat_app: ChatTestApp, name: str) -> str:
    for user_id in ("dono", "u-2", "u-3"):
        chat_app.users.put(user_id, "active")
    response = chat_app.client.post(
        "/api/v1/chat/groups",
        json={"name": name, "participantIds": ["u-2", "u-3"]},
        headers=token("dono"),
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]["id"]


def _remove(chat_app: ChatTestApp, group_id: str) -> None:
    response = chat_app.client.delete(
        f"{BASE}/{group_id}/participants/u-3", headers=token("dono")
    )
    assert response.status_code == 204, response.text


def _all_pages(chat_app: ChatTestApp, user_id: str, limit: int) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    cursor: str | None = None
    while True:
        params: dict[str, Any] = {"limit": limit}
        if cursor is not None:
            params["cursor"] = cursor
        response = chat_app.client.get(BASE, params=params, headers=token(user_id))
        assert response.status_code == 200, response.text
        data = response.json()["data"]
        for item in data["items"]:
            assert_openapi_schema(item, "ConversationSummary")
        items.extend(data["items"])
        cursor = data["nextCursor"]
        if cursor is None:
            return items


def _order_key(item: dict[str, Any]) -> tuple[datetime, str]:
    return datetime.fromisoformat(item["lastActivityAt"]), item["id"]


def test_cenario_2_7_ordem_e_cursor_sem_atividade_posterior_a_saida(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    left_group = _group(chat_app, "Saiu")
    seed_messages(clean_engine, left_group, "dono", 2)
    _remove(chat_app, left_group)
    empty_group = _group(chat_app, "Sem mensagem")
    _remove(chat_app, empty_group)  # saiu sem nenhuma mensagem visivel
    current_group = _group(chat_app, "Participa")
    seed_messages(clean_engine, current_group, "dono", 1)
    # Atividade depois da saida: nao pode trazer o grupo de que saiu para cima.
    seed_messages(clean_engine, left_group, "dono", 5)
    seed_messages(clean_engine, empty_group, "dono", 5)

    for limit in (1, 2, 30):
        items = _all_pages(chat_app, "u-3", limit)
        ids = [item["id"] for item in items]
        assert len(ids) == len(set(ids)), limit
        assert {left_group, empty_group, current_group} <= set(ids)
        assert [_order_key(i) for i in items] == sorted(
            (_order_key(i) for i in items), reverse=True
        )
        by_id = {item["id"]: item for item in items}
        left, empty = by_id[left_group], by_id[empty_group]
        assert left["lastMessage"]["seq"] == 2 and left["lastSeq"] == 2
        assert left["lastActivityAt"] == left["lastMessage"]["createdAt"]
        assert "lastMessage" not in empty and empty["lastSeq"] == 0
        assert empty["lastActivityAt"] == empty["viewer"]["leftAt"]
        for item in (left, empty):
            assert item["hasUnread"] is False
            assert item["viewer"]["leftReason"] == "removed"
        # O grupo de que participa, com mensagem depois da saida dos outros dois, vem antes.
        assert ids.index(current_group) < ids.index(empty_group) < ids.index(left_group)


def test_cenario_2_7_volta_a_regra_de_quem_participa_ao_entrar_de_novo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, "Volta")
    seed_messages(clean_engine, group_id, "dono", 2)
    _remove(chat_app, group_id)
    other = _group(chat_app, "Outro")
    seed_messages(clean_engine, other, "dono", 1)
    seed_messages(clean_engine, group_id, "dono", 3)  # 3 a 5, no intervalo

    before = {item["id"]: item for item in _all_pages(chat_app, "u-3", 30)}
    assert before[group_id]["lastSeq"] == 2

    response = chat_app.client.post(
        f"{BASE}/{group_id}/participants", json={"userIds": ["u-3"]}, headers=token("dono")
    )
    assert response.status_code == 204, response.text
    seed_messages(clean_engine, group_id, "dono", 1)  # 6, no periodo novo

    items = _all_pages(chat_app, "u-3", 30)
    ids = [item["id"] for item in items]
    item = items[ids.index(group_id)]
    assert "leftAt" not in item["viewer"] and "lastReadSeq" in item["viewer"]
    assert item["lastSeq"] == 6 and item["lastMessage"]["seq"] == 6
    assert item["hasUnread"] is True
    assert ids.index(group_id) < ids.index(other)


def test_quem_saiu_ve_a_ultima_mensagem_do_periodo_anterior_ao_voltar_sem_mensagem_nova(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    """A `lastMessage` de quem voltou considera os periodos anteriores (T047)."""

    group_id = _group(chat_app, "Volta sem mensagem")
    seed_messages(clean_engine, group_id, "dono", 2)
    _remove(chat_app, group_id)
    seed_messages(clean_engine, group_id, "dono", 3)  # intervalo
    response = chat_app.client.post(
        f"{BASE}/{group_id}/participants", json={"userIds": ["u-3"]}, headers=token("dono")
    )
    assert response.status_code == 204, response.text

    [item] = [i for i in _all_pages(chat_app, "u-3", 30) if i["id"] == group_id]
    assert item["lastMessage"]["seq"] == 2
    assert item["hasUnread"] is False
    detail = chat_app.client.get(f"{BASE}/{group_id}", headers=token("u-3")).json()["data"]
    assert detail["lastMessage"]["seq"] == 2
