"""Historico da criacao com origem no Chat (T068; cenario 4.4 da historia 4).

A origem entra no item `created` so com `type`, `conversationId` e `messageId`: nunca
com o texto da mensagem nem outro dado da conversa (D9).
"""

from __future__ import annotations

from datetime import UTC, datetime

from memory_uow import MemoryUnitOfWork
from stubs import FakeUsers

from tasks_api.application.create_task import CreateTask, CreateTaskCommand
from tasks_api.domain.permissions import Principal
from tasks_api.domain.task import SourceType, TaskSource
from tasks_api.infrastructure.audit import InMemoryAuditTrail

NOW = datetime(2026, 12, 8, 15, 0, tzinfo=UTC)


def test_cenario_4_4_origem_entra_so_com_os_identificadores() -> None:
    uow = MemoryUnitOfWork()
    create = CreateTask(uow, InMemoryAuditTrail(), FakeUsers(), now=lambda: NOW)

    create(
        Principal(user_id="u-1", permissions=()),
        CreateTaskCommand(
            title="Separar toalhas extras",
            idempotency_key="k-1",
            source=TaskSource(
                type=SourceType.CHAT_MESSAGE, conversation_id="conv-1", message_id="msg-9"
            ),
        ),
        correlation_id=None,
    )

    [entry] = uow.history.entries
    [source] = [item for item in entry.changes if item["field"] == "source"]
    assert source == {
        "field": "source",
        "from": None,
        "to": {"type": "chatMessage", "conversationId": "conv-1", "messageId": "msg-9"},
    }
    assert {item["field"] for item in entry.changes} == {
        "title",
        "description",
        "assigneeId",
        "dueDate",
        "dueTime",
        "status",
        "source",
    }
