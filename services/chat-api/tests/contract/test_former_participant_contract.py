"""Contrato da leitura por quem nao participa mais (SPEC-026, T034 e T064).

- `getConversation` de quem saiu e de quem foi removido: `viewer.leftAt`,
  `viewer.leftReason` e permissoes falsas (cenario 2.2);
- `listConversationHistory` de quem saiu;
- 404 `CONVERSATION_NOT_FOUND` de quem nunca participou nas tres leituras (cenario 2.5);
- `listConversations` com uma conversa de que a pessoa saiu e uma de que foi removida, so
  para leitura, com `hasUnread` falso, pelo texto da T062 (cenario 2.7; DEC-086 q1).
- `viewer.leftReason` `inactivated` em `getConversation` e `listConversations` de quem foi
  inativado e reativado (decisao da Tech Lead de 2026-12-14).

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_history import assert_messages_response, list_messages, seed_messages
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

pytestmark = requires_postgres

BASE = "/api/v1/chat/conversations"
ISO_Z = "Z"


def _group(chat_app: ChatTestApp, name: str, *members: str) -> str:
    for user_id in ("dono", *members, "u-fora"):
        chat_app.users.put(user_id, "active")
    response = chat_app.client.post(
        "/api/v1/chat/groups",
        json={"name": name, "participantIds": list(members)},
        headers=token("dono"),
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]["id"]


def _leave(chat_app: ChatTestApp, group_id: str, user_id: str) -> None:
    response = chat_app.client.post(f"{BASE}/{group_id}/leave", headers=token(user_id))
    assert response.status_code == 204, response.text


def _remove(chat_app: ChatTestApp, group_id: str, user_id: str) -> None:
    response = chat_app.client.delete(
        f"{BASE}/{group_id}/participants/{user_id}", headers=token("dono")
    )
    assert response.status_code == 204, response.text


def _detail(chat_app: ChatTestApp, conversation_id: str, user_id: str) -> dict[str, Any]:
    response = chat_app.client.get(f"{BASE}/{conversation_id}", headers=token(user_id))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["success"] is True
    assert_openapi_schema(body["data"], "Conversation")
    return body["data"]


def _assert_read_only_viewer(view: dict[str, Any], reason: str) -> None:
    viewer = view["viewer"]
    assert viewer["canPublish"] is False
    assert viewer["canManageParticipants"] is False
    assert viewer["canLeave"] is False
    assert viewer["leftReason"] == reason
    assert viewer["leftAt"].endswith(ISO_Z)
    assert viewer["joinedAt"].endswith(ISO_Z)
    assert "lastReadSeq" not in viewer
    assert view["hasUnread"] is False


def test_cenario_2_2_get_conversation_de_quem_saiu(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, "Turno", "u-2", "u-3")
    seed_messages(clean_engine, group_id, "dono", 3)
    _leave(chat_app, group_id, "u-3")
    seed_messages(clean_engine, group_id, "dono", 2)

    data = _detail(chat_app, group_id, "u-3")

    _assert_read_only_viewer(data, "left")
    assert data["viewer"]["role"] == "member"
    assert data["lastSeq"] == 3 and data["lastMessage"]["seq"] == 3
    # `lastActivityAt` e a data da ultima mensagem visivel (D9 do plano).
    assert data["lastActivityAt"] == data["lastMessage"]["createdAt"]
    # Dados da conversa de hoje.
    assert data["name"] == "Turno" and data["owner"]["id"] == "dono"
    assert data["participantsCount"] == 2


def test_cenario_2_2_get_conversation_de_quem_foi_removido_sem_mensagem_visivel(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, "Turno", "u-2", "u-3")
    _remove(chat_app, group_id, "u-3")
    seed_messages(clean_engine, group_id, "dono", 2)

    data = _detail(chat_app, group_id, "u-3")

    _assert_read_only_viewer(data, "removed")
    assert data["lastSeq"] == 0
    assert "lastMessage" not in data
    # Sem mensagem visivel, `lastActivityAt` e o fim do ultimo periodo.
    assert data["lastActivityAt"] == data["viewer"]["leftAt"]


def test_mensagens_e_historico_de_quem_saiu(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, "Turno", "u-2", "u-3")
    seed_messages(clean_engine, group_id, "dono", 3)
    _leave(chat_app, group_id, "u-3")
    seed_messages(clean_engine, group_id, "dono", 2)

    messages = list_messages(chat_app, group_id, "u-3")
    assert messages.status_code == 200, messages.text
    assert_messages_response(messages.json())
    assert [m["seq"] for m in messages.json()["data"]["items"]] == [1, 2, 3]
    assert messages.json()["data"]["hasMoreAfter"] is False

    history = chat_app.client.get(f"{BASE}/{group_id}/history", headers=token("u-3"))
    assert history.status_code == 200, history.text
    body = history.json()
    assert body["success"] is True and set(body["data"]) == {"items", "nextCursor"}
    for item in body["data"]["items"]:
        assert_openapi_schema(item, "HistoryItem")
    assert any(
        item["action"] == "participantLeft" and item["subject"]["id"] == "u-3"
        for item in body["data"]["items"]
    )


def test_cenario_2_5_quem_nunca_participou_recebe_404_nas_tres_leituras(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, "Turno", "u-2")
    seed_messages(clean_engine, group_id, "dono", 2)

    responses = (
        chat_app.client.get(f"{BASE}/{group_id}", headers=token("u-fora")),
        list_messages(chat_app, group_id, "u-fora"),
        list_messages(chat_app, group_id, "u-fora", aroundSeq=1),
        chat_app.client.get(f"{BASE}/{group_id}/history", headers=token("u-fora")),
    )
    for response in responses:
        assert response.status_code == 404
        body = response.json()
        assert body["success"] is False
        assert body["error"]["code"] == "CONVERSATION_NOT_FOUND"


# T064: a lista de conversas (cenario 2.7, DEC-086 q1)


def _list(chat_app: ChatTestApp, user_id: str, **params: Any) -> dict[str, Any]:
    response = chat_app.client.get(BASE, params=params, headers=token(user_id))
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    for item in data["items"]:
        assert_openapi_schema(item, "ConversationSummary")
    return data


def test_cenario_2_7_lista_traz_a_conversa_de_que_saiu_e_a_de_que_foi_removido(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    left_id = _group(chat_app, "Saiu", "u-2", "u-3")
    removed_id = _group(chat_app, "Removido", "u-2", "u-3")
    seed_messages(clean_engine, left_id, "dono", 2)
    seed_messages(clean_engine, removed_id, "dono", 1)
    _leave(chat_app, left_id, "u-3")
    _remove(chat_app, removed_id, "u-3")
    seed_messages(clean_engine, left_id, "dono", 3)  # depois da saida
    seed_messages(clean_engine, removed_id, "dono", 3)

    items = {item["id"]: item for item in _list(chat_app, "u-3")["items"]}

    left, removed = items[left_id], items[removed_id]
    _assert_read_only_viewer(left, "left")
    _assert_read_only_viewer(removed, "removed")
    assert left["lastSeq"] == 2 and left["lastMessage"]["seq"] == 2
    assert removed["lastSeq"] == 1 and removed["lastMessage"]["seq"] == 1
    for item in (left, removed):
        assert item["lastActivityAt"] == item["lastMessage"]["createdAt"]
    # A ordem segue `lastActivityAt`, sem atividade de depois da saida.
    activity = [item["lastActivityAt"] for item in _list(chat_app, "u-3")["items"]]
    assert activity == sorted(activity, key=datetime.fromisoformat, reverse=True)

    # Quem continua participando ve a conversa como antes.
    current = {item["id"]: item for item in _list(chat_app, "u-2")["items"]}
    assert "leftAt" not in current[left_id]["viewer"]
    assert current[left_id]["lastSeq"] == 5


# `leftReason` `inactivated` (decisao da Tech Lead de 2026-12-14)


def _sync_member(chat_app: ChatTestApp, user_id: str, status: str, at: datetime) -> None:
    response = chat_app.client.put(
        f"/api/v1/chat/members/{user_id}",
        json={
            "status": status,
            "propertyId": None,
            "effectiveAt": at.isoformat().replace("+00:00", "Z"),
        },
    )
    assert response.status_code == 204, response.text


def test_inativado_e_reativado_recebe_left_reason_inactivated(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, "Turno", "u-2", "u-3")
    seed_messages(clean_engine, group_id, "dono", 2)
    inactivated_at = datetime.now(UTC) + timedelta(seconds=1)
    _sync_member(chat_app, "u-3", "inactive", inactivated_at)
    _sync_member(chat_app, "u-3", "active", inactivated_at + timedelta(minutes=1))
    seed_messages(clean_engine, group_id, "dono", 1)

    data = _detail(chat_app, group_id, "u-3")
    _assert_read_only_viewer(data, "inactivated")
    assert data["lastSeq"] == 2

    item = next(i for i in _list(chat_app, "u-3")["items"] if i["id"] == group_id)
    _assert_read_only_viewer(item, "inactivated")
