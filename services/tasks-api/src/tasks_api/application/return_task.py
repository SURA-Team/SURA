"""Caso de uso `returnTask`: o responsavel devolve a tarefa a quem criou (SPEC-036, T056;
D5).

As recusas saem nesta ordem (D25): quem nao ve a tarefa recebe "nao encontrada"; depois vem
a versao ausente, a acao que nao cabe (lembrete, concluida ou pedido de quem criou), o motivo
vazio ou longo demais e a versao divergente.

A tarefa fica sem responsavel, com quem devolveu, quando e o motivo, e volta para `todo`. Ela
e o item `returned` sao gravados na mesma transacao (ADR-029), e o evento `TaskReturned` sai
depois do commit, sem o motivo (ADR-008). Nada e devolvido a quem chama: quem devolveu deixa
de ver a tarefa.

Na mesma transacao vai o pedido de envio do aviso a quem criou, sem o motivo, publicado
logo depois do commit (SPEC-037, cenario 2.3). Sem responsavel, os avisos de prazo param.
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
from tasks_api.application.notice_publisher import publish_after_commit, stage_notices
from tasks_api.application.ports.audit_trail import AuditTrail
from tasks_api.application.ports.notification_outbox import (
    ImmediateNotificationPublishing,
)
from tasks_api.application.ports.repositories import UnitOfWork
from tasks_api.application.team_scope import TeamScope
from tasks_api.application.visible_task import read_visible_task
from tasks_api.domain.audit import AuditAction, AuditEvent
from tasks_api.domain.history import (
    ActorType,
    HistoryAction,
    HistoryEntry,
    return_changes,
)
from tasks_api.domain.permissions import Principal
from tasks_api.domain.task import Task, TaskStatus, normalize_return_reason
from tasks_api.domain.task_actions import can_return
from tasks_api.domain.task_notices import return_notices


class ReturnTask:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        audit_trail: AuditTrail,
        *,
        now: Callable[[], datetime] = utc_now,
        team: TeamScope | None = None,
        notifications: ImmediateNotificationPublishing | None = None,
    ) -> None:
        self._team = team
        self._unit_of_work = unit_of_work
        self._audit = audit_trail
        self._now = now
        self._notifications = notifications

    def __call__(
        self,
        principal: Principal,
        task_id: str,
        reason: str,
        *,
        expected_version: int | None,
        correlation_id: str | None,
    ) -> None:
        actor_id = principal.user_id
        assert actor_id is not None, "get_principal recusa o token sem usuario"

        task = self._read(principal, task_id, correlation_id)
        if expected_version is None:
            raise PreconditionRequiredError
        if not can_return(task, actor_id):
            raise TaskActionNotAllowedError

        now = self._now()
        returned = replace(
            task,
            status=TaskStatus.TODO,
            assignee_id=None,
            assignee_property_id=None,
            assignee_sector_id=None,
            returned_by=actor_id,
            returned_at=now,
            return_reason=normalize_return_reason(reason),
            updated_at=now,
        )
        try:
            with self._unit_of_work() as repos:
                saved = repos.tasks.save_if_version(returned, expected_version)
                repos.history.add(
                    HistoryEntry(
                        task_id=task.id,
                        action=HistoryAction.RETURNED,
                        actor_type=ActorType.USER,
                        actor_id=actor_id,
                        occurred_at=now,
                        changes=return_changes(task, saved),
                        correlation_id=correlation_id,
                    )
                )
                notice_keys = stage_notices(
                    repos.outbox, return_notices(saved, actor_id, now), now
                )
        except PreconditionFailedError:
            # Mudou no meio: quem deixou de ver a tarefa recebe "nao encontrada" (D4).
            self._read(principal, task_id, correlation_id)
            raise

        self._audit.record(
            AuditEvent(
                event_id=str(uuid4()),
                action=AuditAction.TASK_RETURNED,
                resource_type=TASK_RESOURCE,
                resource_id=task.id,
                user_id=actor_id,
                correlation_id=correlation_id,
            )
        )
        publish_after_commit(self._notifications, notice_keys, correlation_id)

    def _read(self, principal: Principal, task_id: str, correlation_id: str | None) -> Task:
        return read_visible_task(
            self._unit_of_work,
            self._audit,
            principal,
            task_id,
            correlation_id=correlation_id,
            team=self._team,
        )
