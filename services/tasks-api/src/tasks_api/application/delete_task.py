"""Caso de uso `deleteTask`: quem criou exclui o lembrete (SPEC-036, T065; D9).

As recusas saem nesta ordem (D25): quem nao ve a tarefa recebe "nao encontrada"; depois vem
a versao ausente, a acao que nao cabe (a tarefa atribuida, inclusive a devolvida) e a versao
divergente.

A exclusao e logica: a linha ganha `deleted_at` e o motivo e, com o historico, fica ate o fim
da guarda, contada da exclusao (ADR-046). Ela e o item `deleted` sao gravados na mesma
transacao (ADR-029), e o evento `ReminderDeleted` sai depois do commit (ADR-008).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from uuid import uuid4

from tasks_api.application.create_task import TASK_RESOURCE, utc_now
from tasks_api.application.errors import (
    PreconditionFailedError,
    PreconditionRequiredError,
    TaskActionNotAllowedError,
)
from tasks_api.application.ports.audit_trail import AuditTrail
from tasks_api.application.ports.repositories import UnitOfWork
from tasks_api.application.team_scope import TeamScope
from tasks_api.application.visible_task import read_visible_task
from tasks_api.domain.audit import AuditAction, AuditEvent
from tasks_api.domain.history import (
    ActorType,
    HistoryAction,
    HistoryEntry,
    deletion_changes,
)
from tasks_api.domain.permissions import Principal
from tasks_api.domain.task import Task
from tasks_api.domain.task_actions import can_delete

# Valor de `tasks.deletion_reason`; o outro, `assignee_inactivated`, e da reconciliacao.
DELETED_BY_CREATOR = "deleted_by_creator"


class DeleteTask:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        audit_trail: AuditTrail,
        *,
        now: Callable[[], datetime] = utc_now,
        team: TeamScope | None = None,
    ) -> None:
        self._team = team
        self._unit_of_work = unit_of_work
        self._audit = audit_trail
        self._now = now

    def __call__(
        self,
        principal: Principal,
        task_id: str,
        *,
        expected_version: int | None,
        correlation_id: str | None,
    ) -> None:
        actor_id = principal.user_id
        assert actor_id is not None, "get_principal recusa o token sem usuario"

        task = self._read(principal, task_id, correlation_id)
        if expected_version is None:
            raise PreconditionRequiredError
        if not can_delete(task, actor_id):
            raise TaskActionNotAllowedError

        now = self._now()
        deleted = replace(
            task, deleted_at=now, deletion_reason=DELETED_BY_CREATOR, updated_at=now
        )
        try:
            with self._unit_of_work() as repos:
                saved = repos.tasks.save_if_version(deleted, expected_version)
                repos.history.add(
                    HistoryEntry(
                        task_id=task.id,
                        action=HistoryAction.DELETED,
                        actor_type=ActorType.USER,
                        actor_id=actor_id,
                        occurred_at=now,
                        changes=deletion_changes(task, saved),
                        correlation_id=correlation_id,
                    )
                )
        except PreconditionFailedError:
            # Mudou no meio: o lembrete ja excluido responde "nao encontrada" (D4).
            self._read(principal, task_id, correlation_id)
            raise

        self._audit.record(
            AuditEvent(
                event_id=str(uuid4()),
                action=AuditAction.REMINDER_DELETED,
                resource_type=TASK_RESOURCE,
                resource_id=task.id,
                user_id=actor_id,
                correlation_id=correlation_id,
            )
        )

    def _read(self, principal: Principal, task_id: str, correlation_id: str | None) -> Task:
        return read_visible_task(
            self._unit_of_work,
            self._audit,
            principal,
            task_id,
            correlation_id=correlation_id,
            team=self._team,
        )
