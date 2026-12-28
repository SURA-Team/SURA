"""Desempenho de `listConversationMessages` numa conversa de 10.000 mensagens (SPEC-026,
T017; caso de borda "milhares de mensagens", SC-001 e SC-002 no servidor; pesquisa R10).

Meta do plano: p95 abaixo de 300 ms em cada modo, medido pela chamada HTTP inteira no
cliente de teste (rota, consulta das faixas, janela e perfis dos autores). Os pontos
variam pela conversa toda, para nao medir so a mesma pagina em cache. Rodam com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import random
import statistics
import time
from typing import Any

import pytest
from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_history import list_messages, seed_messages
from chat_realtime import create_group
from sqlalchemy import Engine

pytestmark = requires_postgres

TOTAL = 10_000
SAMPLES = 40
P95_LIMIT_SECONDS = 0.300


@pytest.fixture
def big_conversation(chat_app: ChatTestApp, clean_engine: Engine) -> str:
    for user_id in ("u-1", "u-2", "u-3"):
        chat_app.users.put(user_id)
    conversation_id = create_group(clean_engine, "u-1", "u-2", "u-3")
    # Autores alternados, para a resolucao de perfis ter mais de um autor por pagina.
    for author in ("u-1", "u-2") * 5:
        seed_messages(clean_engine, conversation_id, author, TOTAL // 10)
    return conversation_id


def _params(mode: str, rng: random.Random) -> dict[str, Any]:
    point = rng.randint(1, TOTAL)
    if mode == "latest":
        return {}
    return {mode: point}


@pytest.mark.parametrize("mode", ["latest", "afterSeq", "beforeSeq", "aroundSeq"])
def test_p95_abaixo_de_300_ms_em_cada_modo(
    chat_app: ChatTestApp, big_conversation: str, mode: str
) -> None:
    rng = random.Random(26)
    # Aquecimento: conexao do pool e planos de consulta.
    assert list_messages(chat_app, big_conversation, "u-3").status_code == 200

    durations = []
    for _ in range(SAMPLES):
        params = _params(mode, rng)
        started = time.perf_counter()
        response = list_messages(chat_app, big_conversation, "u-3", **params)
        durations.append(time.perf_counter() - started)
        assert response.status_code == 200
        assert len(response.json()["data"]["items"]) <= 50

    p95 = statistics.quantiles(durations, n=20)[-1]
    assert p95 < P95_LIMIT_SECONDS, f"p95 de {mode}: {p95 * 1000:.0f} ms"
