"""Contrato de `createTask` com a origem no Chat (`POST /api/v1/tasks`; T082, FR-009, D9).

A tarefa guarda so a referencia a mensagem (`TaskSource`), sem consultar o Chat. Rodam
com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from contract_schema import assert_matches
from sqlalchemy import func, select
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

from tasks_api.infrastructure.database.models import TaskModel

pytestmark = requires_postgres

URL = "/api/v1/tasks"
SOURCE = {"type": "chatMessage", "conversationId": "conv-1", "messageId": "msg-1"}


def _create(tasks_app: TasksTestApp, body: dict[str, Any]) -> Any:
    headers = {**full_token("u-1"), "Idempotency-Key": str(uuid.uuid4())}
    return tasks_app.client.post(URL, json=body, headers=headers)


def _count(tasks_app: TasksTestApp) -> int:
    with tasks_app.session_factory() as session:
        return session.execute(select(func.count()).select_from(TaskModel)).scalar_one()


def test_com_origem_da_201_e_devolve_a_origem(tasks_app: TasksTestApp) -> None:
    response = _create(tasks_app, {"title": "Trocar a lampada do 204", "source": SOURCE})

    assert response.status_code == 201
    assert_matches(response.json(), "TaskEnvelope")
    data = response.json()["data"]
    assert data["source"] == SOURCE

    with tasks_app.session_factory() as session:
        row = session.get(TaskModel, uuid.UUID(data["id"]))
    assert row is not None
    assert (row.source_type, row.source_conversation_id, row.source_message_id) == (
        "chatMessage",
        "conv-1",
        "msg-1",
    )


def test_origem_volta_no_get_task(tasks_app: TasksTestApp) -> None:
    created = _create(tasks_app, {"title": "Repor toalhas", "source": SOURCE}).json()["data"]

    response = tasks_app.client.get(f"{URL}/{created['id']}", headers=full_token("u-1"))

    assert response.status_code == 200
    assert response.json()["data"]["source"] == SOURCE


@pytest.mark.parametrize(
    ("source", "field"),
    [
        ({"type": "chatMessage", "messageId": "msg-1"}, "conversationId"),
        ({"type": "chatMessage", "conversationId": "conv-1"}, "messageId"),
        ({"conversationId": "conv-1", "messageId": "msg-1"}, "type"),
        ({**SOURCE, "type": "email"}, "type"),
        ({**SOURCE, "conversationId": "c" * 65}, "conversationId"),
        ({**SOURCE, "messageId": "m" * 65}, "messageId"),
        ({**SOURCE, "conversationId": ""}, "conversationId"),
        ({**SOURCE, "text": "conteudo da conversa"}, "text"),
    ],
    ids=[
        "sem-conversationId",
        "sem-messageId",
        "sem-tipo",
        "tipo-desconhecido",
        "conversationId-com-65",
        "messageId-com-65",
        "conversationId-vazio",
        "campo-a-mais",
    ],
)
def test_origem_invalida_da_400_sem_gravar(
    tasks_app: TasksTestApp, source: dict[str, Any], field: str
) -> None:
    response = _create(tasks_app, {"title": "Repor toalhas", "source": source})

    assert response.status_code == 400
    assert_matches(response.json(), "Error")
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"]["field"] == field
    assert "c" * 65 not in response.text
    assert _count(tasks_app) == 0


def test_identificadores_com_64_caracteres_sao_aceitos(tasks_app: TasksTestApp) -> None:
    source = {**SOURCE, "conversationId": "c" * 64, "messageId": "m" * 64}

    response = _create(tasks_app, {"title": "Repor toalhas", "source": source})

    assert response.status_code == 201
    assert response.json()["data"]["source"] == source
