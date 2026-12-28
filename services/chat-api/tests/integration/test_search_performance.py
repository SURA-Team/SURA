"""Desempenho de `searchMessages` com 100 mil mensagens legiveis (SPEC-033, T015; SC-001;
pesquisa R7).

Meta do plano: p95 abaixo de 500 ms (o SC-001 pede a primeira pagina em ate 2 s), medido
pela chamada HTTP inteira no cliente de teste (rota, consulta, marcacoes, conversas e
perfis). A pessoa le 100 mil mensagens em 40 conversas; outras 100 mil, em 40 conversas
de que ela nao participa, ficam na tabela para a busca nao depender so do tamanho do que
ela le. Casos: palavra rara, palavra comum, so filtro e filtros combinados.

Lento (o preenchimento leva dezenas de segundos): fica fora da suite padrao e roda com
`CHAT_PERF_SEARCH=1`, alem de `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import os
import statistics
import time
from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_realtime import create_group
from chat_search import SEARCH_MESSAGES
from sqlalchemy import Engine, text

PERF_ENV = "CHAT_PERF_SEARCH"

pytestmark = [
    requires_postgres,
    pytest.mark.skipif(
        not os.environ.get(PERF_ENV), reason=f"Defina {PERF_ENV}=1 para medir o SC-001."
    ),
]

CONVERSATIONS = 40
PER_CONVERSATION = 2_500  # 40 x 2.500 = 100 mil legiveis, e outras 100 mil alheias
SAMPLES = 30
P95_LIMIT_SECONDS = 0.500
VIEWER = "u-perf"


def _seed(engine: Engine, conversation_id: str, authors: tuple[str, str]) -> None:
    """Mensagens com texto ja normalizado: `comum` em todas, `raro` em 1 de cada 1.000."""

    with engine.begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO messages (
                    id, conversation_id, seq, author_user_id, client_message_id, body,
                    search_text, created_at
                )
                SELECT gen_random_uuid(), CAST(:id AS uuid), n,
                       CASE WHEN n % 2 = 0 THEN :a1 ELSE :a2 END, gen_random_uuid(),
                       body, body,
                       now() - make_interval(mins => (:count - n))
                FROM (
                    SELECT n,
                           'mensagem comum ' || n || ' escala turno '
                           || CASE WHEN n % 1000 = 0 THEN 'raro ' ELSE '' END
                           || 'texto ' || (n % 97) AS body
                    FROM generate_series(1, :count) AS n
                ) AS rows
                """
            ),
            {"id": conversation_id, "a1": authors[0], "a2": authors[1], "count": PER_CONVERSATION},
        )
        connection.execute(
            text(
                "UPDATE conversations SET last_seq = :count, last_message_at = now(),"
                " last_activity_at = now() WHERE id = CAST(:id AS uuid)"
            ),
            {"id": conversation_id, "count": PER_CONVERSATION},
        )


@pytest.fixture
def big_history(chat_app: ChatTestApp, clean_engine: Engine) -> list[str]:
    for user_id in (VIEWER, "u-a", "u-b", "u-c"):
        chat_app.users.put(user_id)
    readable = []
    for _ in range(CONVERSATIONS):
        conversation_id = create_group(clean_engine, "u-a", VIEWER, "u-b")
        _seed(clean_engine, conversation_id, ("u-a", "u-b"))
        readable.append(conversation_id)
    for _ in range(CONVERSATIONS):
        conversation_id = create_group(clean_engine, "u-c", "u-b")
        _seed(clean_engine, conversation_id, ("u-c", "u-b"))
    with clean_engine.begin() as connection:
        connection.execute(text("ANALYZE messages"))
        connection.execute(text("ANALYZE conversation_participants"))
    return readable


def _p95(chat_app: ChatTestApp, params: dict[str, Any]) -> float:
    assert chat_app.client.get(SEARCH_MESSAGES, params=params, headers=token(VIEWER)).status_code == 200
    durations = []
    for _ in range(SAMPLES):
        started = time.perf_counter()
        response = chat_app.client.get(SEARCH_MESSAGES, params=params, headers=token(VIEWER))
        durations.append(time.perf_counter() - started)
        assert response.status_code == 200, response.text
        assert response.json()["data"]["items"], params
    return statistics.quantiles(durations, n=20)[-1]


def test_sc_001_p95_abaixo_de_500_ms(chat_app: ChatTestApp, big_history: list[str]) -> None:
    cases = {
        "palavra rara": {"q": "raro"},
        "palavra comum": {"q": "comum"},
        "frase": {"q": "escala turno"},
        "so filtro": {"senderId": "u-b"},
        "filtros combinados": {
            "q": "texto",
            "senderId": "u-a",
            "conversationId": big_history[7],
            "createdFrom": "2000-01-01T00:00:00Z",
        },
    }
    results = {name: _p95(chat_app, params) for name, params in cases.items()}
    print("\nSC-001 p95 (ms):", {k: round(v * 1000) for k, v in results.items()})
    for name, p95 in results.items():
        assert p95 < P95_LIMIT_SECONDS, (name, p95)
