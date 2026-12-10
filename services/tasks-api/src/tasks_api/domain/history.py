"""Historico da tarefa (ADR-029; data-model.md, tabela `task_history`).

O item leva a acao, quem fez (usuario ou sistema), a data e hora, as mudancas (campo,
valor anterior e novo), o motivo e o identificador de correlacao (D12). As specs
seguintes acrescentam as suas acoes, como `status_changed`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any

from tasks_api.domain.task import Task


class HistoryAction(StrEnum):
    CREATED = "created"
    ASSIGNEE_CHANGED_BY_SYSTEM = "assignee_changed_by_system"
    DELETED_BY_SYSTEM = "deleted_by_system"


class ActorType(StrEnum):
    USER = "user"
    SYSTEM = "system"


class HistoryReason(StrEnum):
    """Motivo das trocas feitas pelo sistema na reconciliacao (D10)."""

    ASSIGNEE_INACTIVATED = "assignee_inactivated"
    ASSIGNEE_TRANSFERRED = "assignee_transferred"


SYSTEM_ACTIONS = frozenset(
    {HistoryAction.ASSIGNEE_CHANGED_BY_SYSTEM, HistoryAction.DELETED_BY_SYSTEM}
)


class InvalidHistoryEntryError(ValueError):
    """Combinacao de acao, autor e motivo que o modelo de dados nao admite."""


@dataclass(frozen=True, slots=True)
class HistoryEntry:
    """Item do historico, antes de ser gravado."""

    task_id: str
    action: HistoryAction
    actor_type: ActorType
    occurred_at: datetime
    changes: tuple[dict[str, Any], ...]
    actor_id: str | None = None
    reason: HistoryReason | None = None
    correlation_id: str | None = None

    def __post_init__(self) -> None:
        if self.actor_type is ActorType.USER and not self.actor_id:
            raise InvalidHistoryEntryError("O autor e obrigatorio quando e um usuario.")
        if self.action in SYSTEM_ACTIONS:
            if self.actor_type is not ActorType.SYSTEM or self.reason is None:
                raise InvalidHistoryEntryError("A troca do sistema leva autor sistema e motivo.")
        elif self.reason is not None:
            raise InvalidHistoryEntryError("So as trocas do sistema levam motivo.")


def change(field: str, previous: Any, new: Any) -> dict[str, Any]:
    """Uma mudanca no formato `{ "field", "from", "to" }`."""

    return {"field": field, "from": previous, "to": new}


def creation_changes(task: Task) -> tuple[dict[str, Any], ...]:
    """Valores iniciais da tarefa, com `from` nulo (cenario 1 da historia 4).

    A origem entra so com `type`, `conversationId` e `messageId`, nunca com texto da
    conversa (cenario 4 da historia 4).
    """

    source = (
        {
            "type": str(task.source.type),
            "conversationId": task.source.conversation_id,
            "messageId": task.source.message_id,
        }
        if task.source is not None
        else None
    )
    return (
        change("title", None, task.title),
        change("description", None, task.description),
        change("assigneeId", None, task.assignee_id),
        change("dueDate", None, task.due_date.isoformat() if task.due_date else None),
        change("dueTime", None, task.due_time.strftime("%H:%M") if task.due_time else None),
        change("status", None, str(task.status)),
        change("source", None, source),
    )


def creation_entry(task: Task, *, correlation_id: str | None) -> HistoryEntry:
    """Item `created`, com quem criou como autor, no mesmo instante da criacao."""

    return HistoryEntry(
        task_id=task.id,
        action=HistoryAction.CREATED,
        actor_type=ActorType.USER,
        actor_id=task.created_by,
        occurred_at=task.created_at,
        changes=creation_changes(task),
        correlation_id=correlation_id,
    )


def assignee_changes(previous_assignee_id: str, new_assignee_id: str) -> tuple[dict[str, Any], ...]:
    """Troca do responsavel pelo sistema: o anterior e o novo."""

    return (change("assigneeId", previous_assignee_id, new_assignee_id),)
