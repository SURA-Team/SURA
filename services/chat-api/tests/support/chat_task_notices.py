"""Auxiliares do aviso de tarefa e da referencia a mensagem (SPEC-030, historia 5)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from chat_app import ChatTestApp, token
from sqlalchemy import Engine, text

from chat_api.application.ports.tasks_client import TaskSummary

CONVERSATIONS = "/api/v1/chat/conversations"
TASK_TITLE = "Liberar late checkout do 304"


def put_task(
    app: ChatTestApp,
    created_by: str,
    *,
    conversation_id: str | None = None,
    age: timedelta = timedelta(minutes=1),
    task_id: str | None = None,
) -> str:
    """Tarefa no Gerenciamento de Tarefas simulado; `conversation_id` e a origem."""

    task_id = task_id or f"tsk-{uuid.uuid4().hex[:8]}"
    app.tasks.put(
        TaskSummary(
            id=task_id,
            title=TASK_TITLE,
            created_by_id=created_by,
            created_at=datetime.now(UTC) - age,
            source_conversation_id=conversation_id,
        )
    )
    return task_id


def publish(app: ChatTestApp, conversation_id: str, user_id: str, task_id: str, *perms: str) -> Any:
    return app.client.post(
        f"{CONVERSATIONS}/{conversation_id}/task-notices",
        json={"taskId": task_id},
        headers=token(user_id, *perms),
    )


def reference(app: ChatTestApp, conversation_id: str, message_id: str, user_id: str) -> Any:
    return app.client.get(
        f"{CONVERSATIONS}/{conversation_id}/messages/{message_id}/reference",
        headers=token(user_id),
    )


def notice_rows(engine: Engine) -> int:
    with engine.connect() as connection:
        return connection.execute(text("SELECT count(*) FROM task_notices")).scalar_one()


def remove_by_moderation(engine: Engine, message_id: str) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "UPDATE messages SET deleted_at = now(), deleted_by_user_id = 'moderador',"
                " deletion_reason = 'moderation' WHERE id = CAST(:id AS uuid)"
            ),
            {"id": message_id},
        )
