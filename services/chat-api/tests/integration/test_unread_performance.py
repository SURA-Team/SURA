"""Desempenho do total de não lidas e da lista com o contador (SPEC-028, T024).

Meta do plano: `getChatUnreadSummary` e a primeira página de `listConversations` com p95
abaixo de 200 ms, medidos pela chamada HTTP inteira no cliente de teste. O colaborador
participa de 200 grupos, todos com mensagens não lidas, e um em cada quatro está
silenciado, para o total e a lista passarem pela consulta do silêncio. Rodam com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import statistics
import time

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_history import seed_messages
from chat_notifications import CONVERSATIONS, mute, unread_summary
from chat_realtime import create_group
from sqlalchemy import Engine

pytestmark = requires_postgres

CONVERSATIONS_COUNT = 200
MESSAGES_PER_CONVERSATION = 20
SAMPLES = 40
P95_LIMIT_SECONDS = 0.200


@pytest.fixture
def busy_reader(chat_app: ChatTestApp, clean_engine: Engine) -> str:
    for user_id in ("u-1", "u-2"):
        chat_app.users.put(user_id)
    for index in range(CONVERSATIONS_COUNT):
        conversation_id = create_group(clean_engine, "u-2", "u-1", name=f"Grupo {index}")
        seed_messages(clean_engine, conversation_id, "u-2", MESSAGES_PER_CONVERSATION)
        if index % 4 == 0:
            assert mute(chat_app, conversation_id, "u-1").status_code == 200
    return "u-1"


def _p95(call) -> float:  # type: ignore[no-untyped-def]
    assert call().status_code == 200  # aquecimento: pool e planos de consulta
    durations = []
    for _ in range(SAMPLES):
        started = time.perf_counter()
        response = call()
        durations.append(time.perf_counter() - started)
        assert response.status_code == 200
    p95 = statistics.quantiles(durations, n=20)[-1]
    print(f"p95: {p95 * 1000:.0f} ms; mediana: {statistics.median(durations) * 1000:.0f} ms")
    return p95


def test_total_de_nao_lidas_com_p95_abaixo_de_200_ms(
    chat_app: ChatTestApp, busy_reader: str
) -> None:
    expected = (CONVERSATIONS_COUNT - CONVERSATIONS_COUNT // 4) * MESSAGES_PER_CONVERSATION
    assert unread_summary(chat_app, busy_reader).json()["data"]["unreadTotal"] == expected

    p95 = _p95(lambda: unread_summary(chat_app, busy_reader))
    assert p95 < P95_LIMIT_SECONDS, f"p95 de getChatUnreadSummary: {p95 * 1000:.0f} ms"


def test_lista_com_contador_com_p95_abaixo_de_200_ms(
    chat_app: ChatTestApp, busy_reader: str
) -> None:
    def first_page():  # type: ignore[no-untyped-def]
        return chat_app.client.get(CONVERSATIONS, headers=token(busy_reader))

    items = first_page().json()["data"]["items"]
    groups = [item for item in items if item["type"] == "group"]
    assert groups and all(item["unreadCount"] == MESSAGES_PER_CONVERSATION for item in groups)

    p95 = _p95(first_page)
    assert p95 < P95_LIMIT_SECONDS, f"p95 de listConversations: {p95 * 1000:.0f} ms"
