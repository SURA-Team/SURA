"""Carga do SC-001 da SPEC-039 (T009): a primeira pagina em ate 2 s com 10 mil tarefas
visiveis, e o banco usando os indices da busca (D1 e D4).

Grava 10 mil tarefas de quem busca e 40 mil de outras pessoas, direto no banco, com o texto
ja preenchido. Captura a consulta que a API manda ao PostgreSQL e confere o plano dela com
`EXPLAIN`. Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import json
import time
from collections.abc import Iterator
from typing import Any

import pytest
from sqlalchemy import Engine, event, text
from stored_tasks import freeze_clock
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

pytestmark = requires_postgres

URL = "/api/v1/tasks/search"
VISIBLE = 10_000
OTHERS = 40_000
# Quantas das visiveis tem a palavra buscada.
MATCHING = 25
SC_001_SECONDS = 2.0


def _insert(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO tasks (id, title, description, status, created_by, assignee_id,
                    idempotency_key, created_at, updated_at, due_date, completed_at, search_text)
                SELECT gen_random_uuid(),
                    CASE WHEN i <= :matching THEN 'Trocar lâmpada ' || i ELSE 'Tarefa ' || i END,
                    NULL,
                    CASE WHEN i % 4 = 0 THEN 'done' ELSE 'todo' END,
                    CASE WHEN i <= :visible THEN
                        CASE WHEN i % 2 = 0 THEN 'ana' ELSE 'colega-' || (i % 50) END
                    ELSE 'outro-' || (i % 500) END,
                    CASE WHEN i <= :visible THEN
                        CASE WHEN i % 2 = 0 THEN 'colega-' || (i % 50) ELSE 'ana' END
                    ELSE 'outro-' || ((i + 1) % 500) END,
                    'carga-' || i,
                    now(), now(),
                    CASE WHEN i % 3 = 0 THEN NULL ELSE current_date + (i % 60) END,
                    CASE WHEN i % 4 = 0 THEN now() - (i % 400) * interval '1 day' END,
                    CASE WHEN i <= :matching THEN 'trocar lampada ' || i ELSE 'tarefa ' || i END
                FROM generate_series(1, :total) AS i
                """
            ),
            {"matching": MATCHING, "visible": VISIBLE, "total": VISIBLE + OTHERS},
        )
        connection.execute(text("ANALYZE tasks"))


@pytest.fixture
def loaded(tasks_app: TasksTestApp, clean_engine: Engine) -> Iterator[list[tuple[str, Any]]]:
    """O banco carregado e as consultas a `tasks` que a API mandar."""

    _insert(clean_engine)
    freeze_clock(tasks_app)
    statements: list[tuple[str, Any]] = []

    def capture(conn: Any, cursor: Any, statement: str, parameters: Any, *args: Any) -> None:
        if "FROM tasks" in statement and not statement.startswith("EXPLAIN"):
            statements.append((statement, parameters))

    event.listen(clean_engine, "before_cursor_execute", capture)
    yield statements
    event.remove(clean_engine, "before_cursor_execute", capture)


def _plan(engine: Engine, statement: str, parameters: Any) -> str:
    with engine.connect() as connection:
        rows = connection.exec_driver_sql(f"EXPLAIN (FORMAT JSON) {statement}", parameters)
        return json.dumps(rows.scalar_one())


def _timed(tasks_app: TasksTestApp, **params: Any) -> tuple[float, dict[str, Any]]:
    started = time.perf_counter()
    response = tasks_app.client.get(URL, params=params, headers=full_token("ana"))
    elapsed = time.perf_counter() - started
    assert response.status_code == 200, response.text
    return elapsed, response.json()["data"]


def test_sc_001_primeira_pagina_pelo_texto_em_ate_2_segundos_pelo_indice(
    tasks_app: TasksTestApp, clean_engine: Engine, loaded: list[tuple[str, Any]]
) -> None:
    elapsed, data = _timed(tasks_app, q="lampada")

    assert data["pagination"]["totalItems"] == MATCHING
    assert elapsed <= SC_001_SECONDS, f"{elapsed:.2f} s"
    plans = [_plan(clean_engine, *captured) for captured in list(loaded)]
    assert plans and all("ix_tasks_search_text" in plan for plan in plans), plans


def test_sc_001_primeira_pagina_so_com_filtro_em_ate_2_segundos(
    tasks_app: TasksTestApp, clean_engine: Engine, loaded: list[tuple[str, Any]]
) -> None:
    elapsed, data = _timed(tasks_app, status=["todo", "inProgress", "done"])

    assert data["pagination"]["totalItems"] == VISIBLE
    assert elapsed <= SC_001_SECONDS, f"{elapsed:.2f} s"
    # Sem texto, o alcance (criador ou responsavel) vem pelos indices das duas colunas.
    plans = [_plan(clean_engine, *captured) for captured in list(loaded)]
    assert plans and all("ix_tasks_created_by" in plan for plan in plans), plans
    assert all("ix_tasks_assignee_visible" in plan for plan in plans), plans


def test_sc_001_busca_da_equipe_em_ate_2_segundos(
    tasks_app: TasksTestApp, loaded: list[tuple[str, Any]]
) -> None:
    """O gestor de 25 colegas com 5 mil tarefas, criadas por "ana" (T020)."""

    tasks_app.managed_units.give("ana", "hotel-1", "recepcao")
    tasks_app.users.put("ana", "active", "hotel-1", "recepcao", name="Ana")
    for index in range(0, 50, 2):
        tasks_app.users.put(f"colega-{index}", "active", "hotel-1", "recepcao", name=f"C {index}")

    for params, total in (({"q": "lampada"}, MATCHING // 2), ({"due": "noDueDate"}, None)):
        elapsed, data = _timed(tasks_app, scope="team", **params)
        assert elapsed <= SC_001_SECONDS, f"{elapsed:.2f} s"
        assert data["pagination"]["totalItems"] == total or total is None
        assert data["items"]
