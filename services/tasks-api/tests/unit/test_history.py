"""Historico da tarefa (SPEC-035, T016; data-model.md, `task_history`)."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, time

import pytest

from tasks_api.domain.history import (
    ActorType,
    HistoryAction,
    HistoryEntry,
    HistoryReason,
    InvalidHistoryEntryError,
    assignee_changes,
    creation_entry,
)
from tasks_api.domain.task import SourceType, TaskSource, new_task

NOW = datetime(2026, 12, 8, 18, 0, tzinfo=UTC)
FIELDS = ["title", "description", "assigneeId", "dueDate", "dueTime", "status", "source"]


def test_criacao_registra_os_valores_iniciais_com_from_nulo() -> None:
    task = new_task(
        task_id="t-1",
        title="Conferir o estoque",
        description="Na despensa",
        created_by="u-1",
        assignee_id="u-2",
        due_date=date(2026, 12, 10),
        due_time=time(9, 30),
        idempotency_key="k",
        now=NOW,
    )

    entry = creation_entry(task, correlation_id="corr-1")

    assert entry.action is HistoryAction.CREATED
    assert entry.actor_type is ActorType.USER
    assert entry.actor_id == "u-1"
    assert entry.occurred_at == NOW
    assert entry.correlation_id == "corr-1"
    assert [item["field"] for item in entry.changes] == FIELDS
    assert all(item["from"] is None for item in entry.changes)
    assert {item["field"]: item["to"] for item in entry.changes} == {
        "title": "Conferir o estoque",
        "description": "Na despensa",
        "assigneeId": "u-2",
        "dueDate": "2026-12-10",
        "dueTime": "09:30",
        "status": "todo",
        "source": None,
    }


def test_origem_entra_so_com_os_identificadores() -> None:
    # Cenario 4.4: nenhum texto alem dos campos da tarefa entra em `changes`.
    message_text = "Texto da mensagem que nao pode ir ao historico"
    task = new_task(
        task_id="t-1",
        title="Comprar toalhas",
        created_by="u-1",
        idempotency_key="k",
        now=NOW,
        source=TaskSource(SourceType.CHAT_MESSAGE, "conv-1", "msg-1"),
    )

    entry = creation_entry(task, correlation_id=None)

    source = next(item["to"] for item in entry.changes if item["field"] == "source")
    assert source == {"type": "chatMessage", "conversationId": "conv-1", "messageId": "msg-1"}
    assert message_text not in json.dumps(entry.changes)
    assert all(set(item) == {"field", "from", "to"} for item in entry.changes)


def test_troca_pelo_sistema_leva_o_anterior_e_o_novo() -> None:
    entry = HistoryEntry(
        task_id="t-1",
        action=HistoryAction.ASSIGNEE_CHANGED_BY_SYSTEM,
        actor_type=ActorType.SYSTEM,
        occurred_at=NOW,
        changes=assignee_changes("u-2", "u-9"),
        reason=HistoryReason.ASSIGNEE_INACTIVATED,
    )

    assert entry.changes == ({"field": "assigneeId", "from": "u-2", "to": "u-9"},)


def test_item_de_usuario_sem_autor_e_recusado() -> None:
    with pytest.raises(InvalidHistoryEntryError):
        HistoryEntry(
            task_id="t-1",
            action=HistoryAction.CREATED,
            actor_type=ActorType.USER,
            occurred_at=NOW,
            changes=(),
        )


def test_troca_do_sistema_sem_motivo_e_recusada() -> None:
    with pytest.raises(InvalidHistoryEntryError):
        HistoryEntry(
            task_id="t-1",
            action=HistoryAction.DELETED_BY_SYSTEM,
            actor_type=ActorType.SYSTEM,
            occurred_at=NOW,
            changes=(),
        )


def test_criacao_com_motivo_e_recusada() -> None:
    with pytest.raises(InvalidHistoryEntryError):
        HistoryEntry(
            task_id="t-1",
            action=HistoryAction.CREATED,
            actor_type=ActorType.USER,
            actor_id="u-1",
            occurred_at=NOW,
            changes=(),
            reason=HistoryReason.ASSIGNEE_TRANSFERRED,
        )
