"""Historico da tarefa (ADR-029; data-model.md, tabela `task_history`).

O item leva a acao, quem fez (usuario ou sistema), a data e hora, as mudancas (campo,
valor anterior e novo), o motivo do sistema e o identificador de correlacao (D12). Nas
alteracoes da pessoa (SPEC-036, D12), so os campos que mudaram entram em `changes`; o
motivo da devolucao vai em `changes`, e nao em `reason`, que e so das trocas do sistema.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time
from enum import StrEnum
from typing import Any

from tasks_api.domain.task import Task


class HistoryAction(StrEnum):
    CREATED = "created"
    ASSIGNEE_CHANGED_BY_SYSTEM = "assignee_changed_by_system"
    DELETED_BY_SYSTEM = "deleted_by_system"
    UPDATED = "updated"
    STATUS_CHANGED = "status_changed"
    RETURNED = "returned"
    DELETED = "deleted"


class ActorType(StrEnum):
    USER = "user"
    SYSTEM = "system"


class HistoryReason(StrEnum):
    """Motivo das trocas feitas pelo sistema na reconciliacao (SPEC-035, D10)."""

    ASSIGNEE_INACTIVATED = "assignee_inactivated"
    ASSIGNEE_TRANSFERRED = "assignee_transferred"
    # Tarefa devolvida cujo criador foi inativado (SPEC-036, D13; ADR-046).
    CREATOR_INACTIVATED = "creator_inactivated"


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
        change("dueDate", None, _date(task.due_date)),
        change("dueTime", None, _time(task.due_time)),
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


def assignee_changes(
    previous_assignee_id: str | None, new_assignee_id: str | None
) -> tuple[dict[str, Any], ...]:
    """Troca do responsavel: o anterior e o novo; nulo e a tarefa devolvida."""

    return (change("assigneeId", previous_assignee_id, new_assignee_id),)


def update_changes(previous: Task, updated: Task) -> tuple[dict[str, Any], ...]:
    """Edicao (`updated`): cada campo alterado, com o valor anterior e o novo (SC-004)."""

    return _changed(
        ("title", previous.title, updated.title),
        ("description", previous.description, updated.description),
        ("assigneeId", previous.assignee_id, updated.assignee_id),
        ("dueDate", _date(previous.due_date), _date(updated.due_date)),
        ("dueTime", _time(previous.due_time), _time(updated.due_time)),
    )


def status_changes(previous: Task, updated: Task) -> tuple[dict[str, Any], ...]:
    """Mudanca de status (`status_changed`), com `completedAt` ao concluir e ao reabrir."""

    return _changed(
        ("status", str(previous.status), str(updated.status)),
        ("completedAt", _instant(previous.completed_at), _instant(updated.completed_at)),
    )


def return_changes(previous: Task, returned: Task) -> tuple[dict[str, Any], ...]:
    """Devolucao (`returned`): `assigneeId` fica nulo, e entram quem devolveu e o motivo."""

    return _changed(
        ("assigneeId", previous.assignee_id, returned.assignee_id),
        ("status", str(previous.status), str(returned.status)),
        ("returnedById", previous.returned_by, returned.returned_by),
        ("returnReason", previous.return_reason, returned.return_reason),
    )


def deletion_changes(previous: Task, deleted: Task) -> tuple[dict[str, Any], ...]:
    """Exclusao do lembrete (`deleted`): de nulo para o momento da exclusao."""

    return _changed(("deletedAt", _instant(previous.deleted_at), _instant(deleted.deleted_at)))


def _changed(*fields: tuple[str, Any, Any]) -> tuple[dict[str, Any], ...]:
    return tuple(change(name, old, new) for name, old, new in fields if old != new)


def _date(value: date | None) -> str | None:
    return value.isoformat() if value else None


def _time(value: time | None) -> str | None:
    # `is not None`: a meia-noite e uma hora valida.
    return value.strftime("%H:%M") if value is not None else None


def _instant(value: datetime | None) -> str | None:
    return value.isoformat() if value else None
