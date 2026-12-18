"""Pedidos simultaneos do mesmo par criam uma conversa so (T049; FR-002).

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from sqlalchemy import text

pytestmark = requires_postgres

URL = "/api/v1/chat/direct-conversations"


def test_pedidos_simultaneos_do_mesmo_par_criam_uma_conversa(chat_app: ChatTestApp) -> None:
    chat_app.users.put("u-1", "active")
    chat_app.users.put("u-2", "active")
    pairs = [("u-1", "u-2"), ("u-2", "u-1")] * 6

    def open_pair(pair: tuple[str, str]) -> tuple[int, str]:
        user_id, colleague = pair
        response = chat_app.client.post(URL, json={"userId": colleague}, headers=token(user_id))
        return response.status_code, response.json()["data"]["id"]

    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(open_pair, pairs))

    assert {conversation_id for _, conversation_id in results} == {results[0][1]}
    assert [status for status, _ in results].count(201) == 1
    with chat_app.session_factory() as session:
        conversations = session.execute(
            text("SELECT count(*) FROM conversations WHERE type = 'direct'")
        ).scalar()
        participants = session.execute(
            text("SELECT count(*) FROM conversation_participants")
        ).scalar()
    assert conversations == 1
    assert participants == 2
