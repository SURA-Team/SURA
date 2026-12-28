"""Historico e auditoria da criacao (T065; cenario 4.1 da historia 4, SC-005).

A criacao grava o item `created`, com os valores iniciais e `from` nulo, na mesma
transacao da tarefa, e o evento `TaskCreated` sai na auditoria sem titulo nem descricao.
Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from sqlalchemy import func, select
from stubs import FakeUsers
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

from tasks_api.application.create_task import CreateTask, CreateTaskCommand
from tasks_api.domain.audit import AuditAction
from tasks_api.domain.permissions import Principal
from tasks_api.infrastructure.audit import InMemoryAuditTrail
from tasks_api.infrastructure.database.models import TaskHistoryModel, TaskModel
from tasks_api.infrastructure.postgres_history_repository import (
    PostgresHistoryRepository,
)
from tasks_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

pytestmark = requires_postgres

URL = "/api/v1/tasks"
CORRELATION_ID = "7a1d3c5e-2b4f-4a6c-9e8d-1f0a2b3c4d5e"


def _history(tasks_app: TasksTestApp, task_id: str) -> list[TaskHistoryModel]:
    with tasks_app.session_factory() as session:
        return list(
            session.execute(
                select(TaskHistoryModel).where(TaskHistoryModel.task_id == uuid.UUID(task_id))
            ).scalars()
        )


def test_cenario_4_1_criacao_grava_o_item_created_com_os_valores_iniciais(
    tasks_app: TasksTestApp,
) -> None:
    tasks_app.users.put("u-1", property_id="p-1", sector_id="s-1")
    tasks_app.users.put("u-2", property_id="p-1", sector_id="s-2")
    body: dict[str, Any] = {
        "title": "Trocar lampada do quarto 204",
        "description": "O hospede avisou.",
        "assigneeId": "u-2",
        "dueDate": "2099-12-04",
        "dueTime": "14:00",
        "source": {"type": "chatMessage", "conversationId": "conv-1", "messageId": "msg-9"},
    }
    headers = {**full_token("u-1"), "Idempotency-Key": "k-1", "X-Correlation-ID": CORRELATION_ID}

    response = tasks_app.client.post(URL, json=body, headers=headers)
    task_id = response.json()["data"]["id"]

    [item] = _history(tasks_app, task_id)
    with tasks_app.session_factory() as session:
        task = session.get(TaskModel, uuid.UUID(task_id))
    assert task is not None
    assert (item.action, item.actor_type, item.actor_id) == ("created", "user", "u-1")
    assert item.occurred_at == task.created_at
    assert item.correlation_id == CORRELATION_ID
    assert item.reason is None
    assert item.changes == [
        {"field": "title", "from": None, "to": "Trocar lampada do quarto 204"},
        {"field": "description", "from": None, "to": "O hospede avisou."},
        {"field": "assigneeId", "from": None, "to": "u-2"},
        {"field": "dueDate", "from": None, "to": "2099-12-04"},
        {"field": "dueTime", "from": None, "to": "14:00"},
        {"field": "status", "from": None, "to": "todo"},
        {
            "field": "source",
            "from": None,
            "to": {"type": "chatMessage", "conversationId": "conv-1", "messageId": "msg-9"},
        },
    ]


def test_cenario_4_1_evento_task_created_sem_titulo_nem_descricao(
    tasks_app: TasksTestApp,
) -> None:
    headers = {**full_token("u-1"), "Idempotency-Key": "k-1", "X-Correlation-ID": CORRELATION_ID}
    response = tasks_app.client.post(
        URL, json={"title": "Segredo do titulo", "description": "Segredo"}, headers=headers
    )

    [event] = [e for e in tasks_app.audit.list_events() if e.action is AuditAction.TASK_CREATED]
    assert (event.resource_id, event.user_id) == (response.json()["data"]["id"], "u-1")
    assert event.correlation_id == CORRELATION_ID
    assert "Segredo" not in repr(event)


def test_falha_ao_gravar_o_historico_desfaz_a_tarefa(
    tasks_app: TasksTestApp, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken_add(self: PostgresHistoryRepository, entry: Any) -> None:
        raise RuntimeError("falha simulada no historico")

    monkeypatch.setattr(PostgresHistoryRepository, "add", broken_add)
    audit = InMemoryAuditTrail()
    create = CreateTask(PostgresUnitOfWork(tasks_app.session_factory), audit, FakeUsers())

    with pytest.raises(RuntimeError):
        create(
            Principal(user_id="u-1", permissions=()),
            CreateTaskCommand(title="Conferir o cofre", idempotency_key="k-1"),
            correlation_id=None,
        )

    with tasks_app.session_factory() as session:
        assert session.execute(select(func.count()).select_from(TaskModel)).scalar_one() == 0
    assert audit.list_events() == []
