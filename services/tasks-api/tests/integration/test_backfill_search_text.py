"""Rotina de preenchimento do texto buscavel contra o PostgreSQL (SPEC-039, T006; D2).

As tarefas gravadas antes da migracao `tar004a` estao sem texto. A rotina preenche em lotes,
sem tocar em `version` nem em `updated_at`, nao troca o texto de quem ja tem e pode rodar de
novo sem efeito. Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import io
import json
import logging
from datetime import timedelta

from sqlalchemy import text
from stored_tasks import NOW, store_one
from tasks_app import TasksTestApp
from tasks_database import requires_postgres

from tasks_api.application.backfill_search_text import BackfillSearchText
from tasks_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork
from tasks_api.jobs import backfill_search_text

pytestmark = requires_postgres


def _forget_search_text(tasks_app: TasksTestApp) -> None:
    """Como as tarefas de antes da migracao."""

    with tasks_app.session_factory.begin() as session:
        session.execute(text("UPDATE tasks SET search_text = NULL"))


def _rows(tasks_app: TasksTestApp) -> dict[str, tuple[str | None, int, object]]:
    with tasks_app.session_factory() as session:
        rows = session.execute(
            text("SELECT id, search_text, version, updated_at FROM tasks")
        ).all()
    return {str(row.id): (row.search_text, row.version, row.updated_at) for row in rows}


def test_preenche_em_lotes_sem_tocar_em_version_nem_em_updated_at(
    tasks_app: TasksTestApp,
) -> None:
    tasks = [
        store_one(tasks_app, title=f"Lâmpada {index}", created_at=NOW + timedelta(seconds=index))
        for index in range(5)
    ]
    deleted = store_one(tasks_app, title="Lembrete excluído", deleted_at=NOW)
    _forget_search_text(tasks_app)
    before = _rows(tasks_app)

    report = BackfillSearchText(PostgresUnitOfWork(tasks_app.session_factory), batch_size=2).run()

    after = _rows(tasks_app)
    assert (report.filled, report.batches) == (6, 3)
    for task in [*tasks, deleted]:
        search_text, version, updated_at = after[task.id]
        assert (version, updated_at) == before[task.id][1:]
        assert search_text is not None
    assert after[tasks[0].id][0] == "lampada 0"


def test_nao_troca_o_texto_de_quem_ja_tem_e_roda_de_novo_sem_efeito(
    tasks_app: TasksTestApp,
) -> None:
    old = store_one(tasks_app, title="Repor toalhas")
    edited = store_one(tasks_app, title="Título novo")
    _forget_search_text(tasks_app)
    with tasks_app.session_factory.begin() as session:
        # A edicao no meio do preenchimento ja gravou o texto dela.
        session.execute(
            text("UPDATE tasks SET search_text = 'titulo novo editado' WHERE id = :id"),
            {"id": edited.id},
        )
    backfill = BackfillSearchText(PostgresUnitOfWork(tasks_app.session_factory))

    assert backfill.run().filled == 1
    assert backfill.run().filled == 0
    rows = _rows(tasks_app)
    assert rows[old.id][0] == "repor toalhas"
    assert rows[edited.id][0] == "titulo novo editado"


def test_a_rotina_escreve_o_resumo_sem_titulo(tasks_app: TasksTestApp) -> None:
    store_one(tasks_app, title="Segredo da tarefa")
    _forget_search_text(tasks_app)
    stream = io.StringIO()
    logger = logging.getLogger("tests.tasks.backfill")
    logger.handlers = [logging.StreamHandler(stream)]
    logger.setLevel(logging.INFO)
    logger.propagate = False

    code = backfill_search_text.main(
        BackfillSearchText(PostgresUnitOfWork(tasks_app.session_factory)), logger
    )

    record = json.loads(stream.getvalue())
    assert code == 0
    assert (record["eventType"], record["filled"], record["batches"]) == (
        "tasks_search_text_backfill_finished",
        1,
        1,
    )
    assert "Segredo" not in stream.getvalue()
