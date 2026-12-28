"""Campos novos de `Message` contra o Contrato OpenAPI de Chat (SPEC-030, T009).

Nesta entrega (historia 1), `reactions`: presente na mensagem com reacao, ausente sem
reacao e na mensagem excluida, que continua so com a lista fechada da SPEC-031 (ADR-059).
Os demais campos (`mentions`, `replyTo`, `threadRootId`, `thread`, `sticker` e `task`)
entram nos testes das historias 2 a 5. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_edit import delete
from chat_pins import send
from chat_reactions import BASE, THUMBS, react
from chat_realtime import create_group
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

pytestmark = requires_postgres


def _items(chat_app: ChatTestApp, conversation_id: str, user_id: str) -> list[dict]:  # type: ignore[type-arg]
    response = chat_app.client.get(f"{BASE}/{conversation_id}/messages", headers=token(user_id))
    assert response.status_code == 200, response.text
    return response.json()["data"]["items"]


def test_reactions_na_lista_e_ausente_sem_reacao_e_na_excluida(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "dono", "u-2")
    with_reaction = send(chat_app, group_id, "dono", body="um")["id"]
    without = send(chat_app, group_id, "dono", body="dois")["id"]
    deleted = send(chat_app, group_id, "dono", body="tres")["id"]
    react(chat_app, group_id, with_reaction, "u-2", THUMBS)
    react(chat_app, group_id, deleted, "u-2", THUMBS)
    assert delete(chat_app, group_id, deleted, "dono").status_code in (200, 204)

    items = {item["id"]: item for item in _items(chat_app, group_id, "u-2")}

    for item in items.values():
        assert_openapi_schema(item, "Message")
    assert items[with_reaction]["reactions"] == [
        {"emoji": THUMBS, "count": 1, "reactedByMe": True}
    ]
    assert "reactions" not in items[without]
    assert "reactions" not in items[deleted]
