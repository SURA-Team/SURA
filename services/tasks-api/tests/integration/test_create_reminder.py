"""Lembrete gravado no banco e leitura recusada na auditoria (T035; cenarios 1.2 e 1.4).

Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from datetime import date, time
from typing import Any

from sqlalchemy import select
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

from tasks_api.domain.audit import AuditAction, AuditCategory
from tasks_api.infrastructure.database.models import TaskHistoryModel, TaskModel

pytestmark = requires_postgres

URL = "/api/v1/tasks"
CORRELATION_ID = "3f6c2a1e-9d4b-4c7a-8e21-5b0f7d9a1c33"


def _create(tasks_app: TasksTestApp, body: dict[str, Any], key: str = "chave-1") -> Any:
    headers = {
        **full_token("u-1"),
        "Idempotency-Key": key,
        "X-Correlation-ID": CORRELATION_ID,
    }
    return tasks_app.client.post(URL, json=body, headers=headers)


def test_cenario_1_2_grava_o_prazo_com_data_e_hora(tasks_app: TasksTestApp) -> None:
    response = _create(
        tasks_app,
        {
            "title": "Revisar a escala",
            "description": "Folgas de dezembro.",
            "dueDate": "2099-12-05",
            "dueTime": "13:00",
        },
    )
    task_id = uuid.UUID(response.json()["data"]["id"])

    with tasks_app.session_factory() as session:
        row = session.get(TaskModel, task_id)
        history = session.execute(
            select(TaskHistoryModel).where(TaskHistoryModel.task_id == task_id)
        ).scalars().all()

    assert row is not None
    assert row.due_date == date(2099, 12, 5)
    assert row.due_time == time(13, 0)
    assert row.status == "todo"
    assert row.created_by == row.assignee_id == "u-1"
    assert row.idempotency_key == "chave-1"
    # O lembrete nasce sem propriedade e setor: a reconciliacao preenche (Fase 6).
    assert row.assignee_property_id is None and row.assignee_sector_id is None
    assert row.created_by_property_id is None and row.created_by_sector_id is None
    assert [(item.action, item.actor_type, item.actor_id) for item in history] == [
        ("created", "user", "u-1")
    ]
    assert history[0].correlation_id == CORRELATION_ID
    assert history[0].occurred_at == row.created_at


def test_criacao_emite_task_created_sem_titulo_nem_descricao(tasks_app: TasksTestApp) -> None:
    response = _create(tasks_app, {"title": "Revisar a escala", "description": "Folgas."})
    _create(tasks_app, {"title": "Revisar a escala"})  # repetido: sem novo evento

    events = [
        event
        for event in tasks_app.audit.list_events()
        if event.action is AuditAction.TASK_CREATED
    ]
    assert len(events) == 1
    event = events[0]
    assert event.category is AuditCategory.REGISTRATION_CHANGES
    assert event.resource_type == "task"
    assert event.resource_id == response.json()["data"]["id"]
    assert event.user_id == "u-1"
    assert event.correlation_id == CORRELATION_ID
    assert event.success is True
    assert "title" not in event.metadata and "description" not in event.metadata


def test_repetido_nao_grava_novo_historico(tasks_app: TasksTestApp) -> None:
    _create(tasks_app, {"title": "Revisar a escala"})
    _create(tasks_app, {"title": "Revisar a escala"})

    with tasks_app.session_factory() as session:
        assert len(session.execute(select(TaskHistoryModel)).scalars().all()) == 1


def test_cenario_1_4_leitura_por_outra_pessoa_grava_task_access_denied(
    tasks_app: TasksTestApp,
) -> None:
    task_id = _create(tasks_app, {"title": "Conferir o cofre"}).json()["data"]["id"]

    response = tasks_app.client.get(
        f"{URL}/{task_id}",
        headers={**full_token("u-2"), "X-Correlation-ID": CORRELATION_ID},
    )

    assert response.status_code == 404
    denied = [
        event
        for event in tasks_app.audit.list_events()
        if event.action is AuditAction.TASK_ACCESS_DENIED
    ]
    assert len(denied) == 1
    assert denied[0].category is AuditCategory.SECURITY
    assert denied[0].resource_type == "task"
    assert denied[0].resource_id == task_id
    assert denied[0].user_id == "u-2"
    assert denied[0].correlation_id == CORRELATION_ID
    assert denied[0].success is False


def test_tarefa_inexistente_nao_gera_task_access_denied(tasks_app: TasksTestApp) -> None:
    response = tasks_app.client.get(f"{URL}/{uuid.uuid4()}", headers=full_token("u-2"))

    assert response.status_code == 404
    assert all(
        event.action is not AuditAction.TASK_ACCESS_DENIED
        for event in tasks_app.audit.list_events()
    )
