"""Caso de uso `changeTaskStatus`: andamento, conclusao e reabertura (SPEC-036, T036; D7).

A ordem das conferencias e a da D4: quem nao ve a tarefa recebe "nao encontrada"; o status
que a tarefa ja tem a devolve sem gravar, mesmo com a versao antiga (toque duplo); so
depois vem a versao ausente, a acao que nao cabe a quem pede e a versao divergente.

A tarefa e o item `status_changed` sao gravados na mesma transacao (ADR-029), e o evento
`TaskStatusChanged` sai depois do commit (ADR-008). Quando a gravacao falha pela versao, a
tarefa e lida de novo, noutra unidade de trabalho e com a regra de quem ve: se outro pedido
ja deixou o status pedido, ele vale para os dois; senao, "versao divergente".

A conclusao grava, na mesma transacao, o pedido de envio do aviso a quem criou, publicado
logo depois do commit (SPEC-037, cenario 2.2). A reabertura nao avisa ninguem (2.7), mas
arma de novo os avisos de prazo (cenario 1.9, D5).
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
from tasks_api.domain.deadline_notices import rearm_if_needed
from tasks_api.domain.history import (
    ActorType,
    HistoryAction,
    HistoryEntry,
    status_changes,
)
from tasks_api.domain.permissions import Principal
from tasks_api.domain.task import Task, TaskStatus
from tasks_api.domain.task_actions import ActionDecision, can_change_status
from tasks_api.domain.task_notices import status_notices


class ChangeTaskStatus:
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
        target: TaskStatus,
        *,
        expected_version: int | None,
        correlation_id: str | None,
    ) -> Task:
        actor_id = principal.user_id
        assert actor_id is not None, "get_principal recusa o token sem usuario"

        task = self._read(principal, task_id, correlation_id)
        decision = can_change_status(task, actor_id, target)
        if decision is ActionDecision.NO_CHANGE:
            return task
        if expected_version is None:
            raise PreconditionRequiredError
        if not decision:
            raise TaskActionNotAllowedError

        now = self._now()
        changed = replace(
            task,
            status=target,
            # So a concluida tem data de conclusao; a reabertura a limpa (FR-005).
            completed_at=now if target is TaskStatus.DONE else None,
            updated_at=now,
        )
        changed = rearm_if_needed(task, changed, now)
        try:
            with self._unit_of_work() as repos:
                saved = repos.tasks.save_if_version(changed, expected_version)
                repos.history.add(
                    HistoryEntry(
                        task_id=task.id,
                        action=HistoryAction.STATUS_CHANGED,
                        actor_type=ActorType.USER,
                        actor_id=actor_id,
                        occurred_at=now,
                        changes=status_changes(task, saved),
                        correlation_id=correlation_id,
                    )
                )
                notice_keys = stage_notices(
                    repos.outbox, status_notices(task, saved, actor_id, now), now
                )
        except PreconditionFailedError:
            current = self._read(principal, task_id, correlation_id)
            if current.status is target:
                return current
            raise

        self._audit.record(
            AuditEvent(
                event_id=str(uuid4()),
                action=AuditAction.TASK_STATUS_CHANGED,
                resource_type=TASK_RESOURCE,
                resource_id=task.id,
                user_id=actor_id,
                correlation_id=correlation_id,
            )
        )
        publish_after_commit(self._notifications, notice_keys, correlation_id)
        return saved

    def _read(self, principal: Principal, task_id: str, correlation_id: str | None) -> Task:
        return read_visible_task(
            self._unit_of_work,
            self._audit,
            principal,
            task_id,
            correlation_id=correlation_id,
            team=self._team,
        )
