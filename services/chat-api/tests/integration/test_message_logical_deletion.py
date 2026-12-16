"""Exclusao logica da mensagem (SPEC-031, T051; cenario 2.1; pesquisa R5; ADR-059, itens 5
e 6; D-031-1).

- `messages.body` e as versoes continuam no banco depois da exclusao;
- `listConversationMessages` devolve o aviso no mesmo `seq`, sem o texto;
- a previa da lista de conversas vem sem o texto, e `lastActivityAt` e a ordem da lista
  nao mudam;
- editar a excluida responde 404 `MESSAGE_NOT_FOUND`.

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_edit import delete, edit, requires_edit_core, send
from chat_realtime import create_group
from sqlalchemy import Engine, text

pytestmark = [requires_postgres, requires_edit_core]

BASE = "/api/v1/chat/conversations"


def _stored(engine: Engine, message_id: str) -> Any:
    with engine.connect() as connection:
        return connection.execute(
            text(
                "SELECT body, seq, edited_at, deleted_at, deleted_by_user_id, deletion_reason"
                " FROM messages WHERE id = :id"
            ),
            {"id": message_id},
        ).one()


def _versions(engine: Engine, message_id: str) -> list[tuple[int, str]]:
    with engine.connect() as connection:
        return [
            (row.version, row.body)
            for row in connection.execute(
                text(
                    "SELECT version, body FROM message_versions"
                    " WHERE message_id = :id ORDER BY version"
                ),
                {"id": message_id},
            )
        ]


def _conversation_row(engine: Engine, conversation_id: str) -> Any:
    with engine.connect() as connection:
        return connection.execute(
            text(
                "SELECT last_seq, last_message_at, last_activity_at FROM conversations"
                " WHERE id = :id"
            ),
            {"id": conversation_id},
        ).one()


def _list(chat_app: ChatTestApp, user_id: str, ids: set[str]) -> list[dict[str, Any]]:
    response = chat_app.client.get(BASE, headers=token(user_id))
    assert response.status_code == 200, response.text
    return [item for item in response.json()["data"]["items"] if item["id"] in ids]


def test_cenario_2_1_texto_e_versoes_ficam_no_banco_e_nenhuma_leitura_os_devolve(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-1")
    chat_app.users.put("u-2")
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    sent = send(chat_app, conversation_id, token("u-1"), "Texto original sigiloso")
    edited = edit(chat_app, conversation_id, sent["id"], "u-1", "Texto editado sigiloso")
    assert edited.status_code == 200, edited.text

    response = delete(chat_app, conversation_id, sent["id"], "u-1")

    assert response.status_code == 200, response.text
    stored = _stored(clean_engine, sent["id"])
    # ADR-059, item 5: o texto e as versoes ficam guardados ate o expurgo.
    assert stored.body == "Texto editado sigiloso"
    assert stored.edited_at is not None
    assert (stored.deleted_by_user_id, stored.deletion_reason) == ("u-1", "author")
    assert stored.seq == sent["seq"]
    assert _versions(clean_engine, sent["id"]) == [(1, "Texto original sigiloso")]
    # ADR-059, item 6: nenhuma leitura devolve o texto, nem ao autor.
    for user_id in ("u-1", "u-2"):
        page = chat_app.client.get(f"{BASE}/{conversation_id}/messages", headers=token(user_id))
        assert page.status_code == 200, page.text
        assert "sigiloso" not in page.text
        [item] = page.json()["data"]["items"]
        assert (item["id"], item["seq"]) == (sent["id"], sent["seq"])
        assert item["deletion"]["by"] == "author"
        assert "body" not in item and "editedAt" not in item
        detail = chat_app.client.get(f"{BASE}/{conversation_id}", headers=token(user_id))
        assert detail.status_code == 200, detail.text
        assert "sigiloso" not in detail.text
        assert detail.json()["data"]["lastMessage"]["deletion"]["by"] == "author"


def test_a_exclusao_nao_muda_last_activity_at_nem_a_ordem_da_lista(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-1")
    chat_app.users.put("u-2")
    older = create_group(clean_engine, "u-1", "u-2", name="Antiga")
    newer = create_group(clean_engine, "u-1", "u-2", name="Recente")
    send(chat_app, older, token("u-2"), "Primeira")
    sent = send(chat_app, newer, token("u-1"), "Segunda sigilosa")
    before_rows = {cid: _conversation_row(clean_engine, cid) for cid in (older, newer)}
    before_list = _list(chat_app, "u-2", {older, newer})
    assert [item["id"] for item in before_list] == [newer, older]

    assert delete(chat_app, newer, sent["id"], "u-1").status_code == 200

    after_list = _list(chat_app, "u-2", {older, newer})
    assert [item["id"] for item in after_list] == [newer, older]
    for before, after in zip(before_list, after_list, strict=True):
        assert after["lastActivityAt"] == before["lastActivityAt"]
        assert after.get("lastSeq") == before.get("lastSeq")
    for cid in (older, newer):
        assert _conversation_row(clean_engine, cid) == before_rows[cid]
    preview = after_list[0]["lastMessage"]
    assert "body" not in preview
    assert preview["deletion"]["by"] == "author"
    assert preview["seq"] == sent["seq"]


def test_d_031_1_editar_a_excluida_responde_404_sem_gravar(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-1")
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    sent = send(chat_app, conversation_id, token("u-1"), "Original")
    assert delete(chat_app, conversation_id, sent["id"], "u-1").status_code == 200

    response = edit(chat_app, conversation_id, sent["id"], "u-1", "Texto novo")

    assert response.status_code == 404, response.text
    assert response.json()["error"]["code"] == "MESSAGE_NOT_FOUND"
    stored = _stored(clean_engine, sent["id"])
    assert (stored.body, stored.edited_at) == ("Original", None)
    assert _versions(clean_engine, sent["id"]) == []
