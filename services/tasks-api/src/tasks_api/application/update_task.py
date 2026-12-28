"""Caso de uso `updateTask`: edicao e troca do responsavel, por quem criou (SPEC-036, T047;
D6).

As recusas saem nesta ordem (D25): quem nao ve a tarefa recebe "nao encontrada"; depois vem
a versao ausente, a acao que nao cabe a quem pede, o campo invalido e a versao divergente. O
pedido que nao muda nada devolve a tarefa sem gravar, mesmo com a versao antiga (D4).

Escolher a si mesmo torna a tarefa um lembrete, e escolher um colega, com a mesma conferencia
da criacao, torna o lembrete uma tarefa (FR-008). Nos dois casos, a devolucao e limpa. Manter
o responsavel nao consulta Usuarios.

A tarefa e o item `updated` sao gravados na mesma transacao (ADR-029), e o evento
`TaskUpdated` sai depois do commit, sem titulo nem descricao (ADR-008).

Na mesma transacao vao os pedidos de envio dos avisos de troca de responsavel e de prazo
alterado, publicados logo depois do commit (SPEC-037, cenarios 2.1, 2.4 e 2.5). A mudanca
do prazo ou do responsavel arma de novo os avisos de prazo (D5).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import date, datetime, time
from enum import Enum
from typing import Final
from uuid import uuid4

from tasks_api.application.assignee_eligibility import with_eligible_assignee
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
from tasks_api.application.ports.user_directory import UserDirectory
from tasks_api.application.team_scope import TeamScope
from tasks_api.application.visible_task import read_visible_task
from tasks_api.domain.audit import AuditAction, AuditEvent
from tasks_api.domain.deadline_notices import rearm_if_needed
from tasks_api.domain.history import (
    ActorType,
    HistoryAction,
    HistoryEntry,
    update_changes,
)
from tasks_api.domain.permissions import Principal
from tasks_api.domain.task import (
    Task,
    normalize_description,
    normalize_title,
    validate_due,
)
from tasks_api.domain.task_actions import can_edit
from tasks_api.domain.task_notices import update_notices


class Unset(Enum):
    """Campo que o pedido nao enviou; `None` e o pedido de limpar o campo."""

    UNSET = "unset"


UNSET: Final = Unset.UNSET


@dataclass(frozen=True, slots=True)
class UpdateTaskCommand:
    """Pedido de edicao, ja validado no formato: so os campos enviados mudam."""

    title: str | Unset = UNSET
    description: str | None | Unset = UNSET
    due_date: date | None | Unset = UNSET
    due_time: time | None | Unset = UNSET
    assignee_id: str | Unset = UNSET


class UpdateTask:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        audit_trail: AuditTrail,
        users: UserDirectory,
        *,
        now: Callable[[], datetime] = utc_now,
        team: TeamScope | None = None,
        notifications: ImmediateNotificationPublishing | None = None,
    ) -> None:
        self._team = team
        self._unit_of_work = unit_of_work
        self._audit = audit_trail
        self._users = users
        self._now = now
        self._notifications = notifications

    def __call__(
        self,
        principal: Principal,
        task_id: str,
        command: UpdateTaskCommand,
        *,
        expected_version: int | None,
        correlation_id: str | None,
    ) -> Task:
        actor_id = principal.user_id
        assert actor_id is not None, "get_principal recusa o token sem usuario"

        task = self._read(principal, task_id, correlation_id)
        if expected_version is None:
            raise PreconditionRequiredError
        if not can_edit(task, actor_id):
            raise TaskActionNotAllowedError

        changed = _apply(task, command)
        if not update_changes(task, changed):
            return task
        # Antes de consultar Usuarios: a versao que ja divergiu nao seria gravada.
        if task.version != expected_version:
            raise PreconditionFailedError
        if changed.assignee_id != task.assignee_id and not changed.reminder:
            changed = with_eligible_assignee(self._users, changed, correlation_id)

        now = self._now()
        changed = rearm_if_needed(task, replace(changed, updated_at=now), now)
        try:
            with self._unit_of_work() as repos:
                saved = repos.tasks.save_if_version(changed, expected_version)
                repos.history.add(
                    HistoryEntry(
                        task_id=task.id,
                        action=HistoryAction.UPDATED,
                        actor_type=ActorType.USER,
                        actor_id=actor_id,
                        occurred_at=now,
                        changes=update_changes(task, saved),
                        correlation_id=correlation_id,
                    )
                )
                notice_keys = stage_notices(
                    repos.outbox, update_notices(task, saved, actor_id, now), now
                )
        except PreconditionFailedError:
            # Mudou no meio: quem deixou de ver a tarefa recebe "nao encontrada" (D4).
            self._read(principal, task_id, correlation_id)
            raise

        self._audit.record(
            AuditEvent(
                event_id=str(uuid4()),
                action=AuditAction.TASK_UPDATED,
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


def _apply(task: Task, command: UpdateTaskCommand) -> Task:
    """A tarefa com os campos enviados, pelas regras da criacao (SPEC-035, D2 e D7)."""

    title = task.title if command.title is UNSET else normalize_title(command.title)
    description = (
        task.description
        if command.description is UNSET
        else normalize_description(command.description)
    )
    due_date = task.due_date if command.due_date is UNSET else command.due_date
    if command.due_time is not UNSET:
        due_time = command.due_time
    else:
        # Limpar o prazo limpa a hora gravada; a hora enviada sem prazo e recusada.
        due_time = task.due_time if due_date is not None else None

    changed = replace(
        task,
        title=title,
        description=description,
        due_date=due_date,
        due_time=validate_due(due_date, due_time),
    )
    if command.assignee_id is UNSET or command.assignee_id == task.assignee_id:
        return changed
    return replace(
        changed,
        assignee_id=command.assignee_id,
        # Do colega, vem da conferencia; do lembrete, a reconciliacao preenche, como na
        # criacao.
        assignee_property_id=None,
        assignee_sector_id=None,
        returned_by=None,
        returned_at=None,
        return_reason=None,
    )
