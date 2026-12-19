"""Caso de uso `createTask` (SPEC-035, T036, T037 e T058).

Sem responsavel, ou com quem cria como responsavel, a tarefa e um lembrete (D6), sem
consulta a Usuarios (D5), com a propriedade e o setor nulos, que a reconciliacao preenche
(Fase 6). Com um colega, a conferencia e a de `assignee_eligibility.py`, que tambem guarda
a propriedade e o setor do responsavel e os de quem criou (DEC-035). Sem Usuarios,
`DependencyUnavailableError` (HTTP 503) e nada e gravado.

A chave repetida e procurada antes da chamada a Usuarios, e a chamada sai fora da
transacao, para nao segurar o banco enquanto espera outro servico.

A tarefa e o item `created` do historico sao gravados na mesma transacao (ADR-029), e o
evento `TaskCreated` sai depois do commit (ADR-008). O pedido repetido com a mesma
`Idempotency-Key` devolve a tarefa ja criada, sem historico nem auditoria novos, e o
corpo dele e ignorado (D8).

A tarefa criada para um colega grava, na mesma transacao, o pedido de envio do aviso de
atribuicao, publicado logo depois do commit (SPEC-037, cenario 2.1, D3). Os avisos de prazo
valem a partir da criacao (D5).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from uuid import uuid4

from tasks_api.application.assignee_eligibility import with_eligible_assignee
from tasks_api.application.notice_publisher import publish_after_commit, stage_notices
from tasks_api.application.ports.audit_trail import AuditTrail
from tasks_api.application.ports.notification_outbox import (
    ImmediateNotificationPublishing,
)
from tasks_api.application.ports.repositories import (
    DuplicateIdempotencyKeyError,
    UnitOfWork,
)
from tasks_api.application.ports.user_directory import UserDirectory
from tasks_api.domain.audit import AuditAction, AuditEvent
from tasks_api.domain.history import creation_entry
from tasks_api.domain.permissions import Principal
from tasks_api.domain.task import Task, TaskSource, new_task
from tasks_api.domain.task_notices import creation_notices

TASK_RESOURCE = "task"


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_task_id() -> str:
    return str(uuid4())


@dataclass(frozen=True, slots=True)
class CreateTaskCommand:
    """Pedido de criacao, ja validado no formato pelo schema do contrato."""

    title: str
    idempotency_key: str
    description: str | None = None
    assignee_id: str | None = None
    due_date: date | None = None
    due_time: time | None = None
    source: TaskSource | None = None


@dataclass(frozen=True, slots=True)
class CreateTaskResult:
    """A tarefa e se ela foi criada agora (201) ou ja existia pela mesma chave (200)."""

    task: Task
    created: bool


class CreateTask:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        audit_trail: AuditTrail,
        users: UserDirectory,
        *,
        now: Callable[[], datetime] = utc_now,
        new_id: Callable[[], str] = new_task_id,
        notifications: ImmediateNotificationPublishing | None = None,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._audit = audit_trail
        self._users = users
        self._now = now
        self._new_id = new_id
        self._notifications = notifications

    def __call__(
        self,
        principal: Principal,
        command: CreateTaskCommand,
        *,
        correlation_id: str | None,
    ) -> CreateTaskResult:
        created_by = principal.user_id
        assert created_by is not None, "get_principal recusa o token sem usuario"

        with self._unit_of_work() as repos:
            # O repetido e procurado antes de validar o corpo, que e ignorado (D8).
            existing = repos.tasks.get_by_idempotency_key(created_by, command.idempotency_key)
        if existing is not None:
            return CreateTaskResult(existing, created=False)

        # As regras puras primeiro: o titulo invalido nao chega a consultar Usuarios.
        task = new_task(
            task_id=self._new_id(),
            title=command.title,
            created_by=created_by,
            idempotency_key=command.idempotency_key,
            now=self._now(),
            description=command.description,
            assignee_id=command.assignee_id,
            due_date=command.due_date,
            due_time=command.due_time,
            source=command.source,
        )
        if not task.reminder:
            task = with_eligible_assignee(self._users, task, correlation_id)

        with self._unit_of_work() as repos:
            try:
                repos.tasks.add(task)
            except DuplicateIdempotencyKeyError:
                # Dois pedidos juntos: o `unique` recusou este; vale a tarefa do outro.
                winner = repos.tasks.get_by_idempotency_key(
                    created_by, command.idempotency_key
                )
                assert winner is not None, "a chave repetida ja foi gravada"
                return CreateTaskResult(winner, created=False)
            repos.history.add(creation_entry(task, correlation_id=correlation_id))
            notice_keys = stage_notices(repos.outbox, creation_notices(task), task.created_at)

        self._audit.record(
            AuditEvent(
                event_id=str(uuid4()),
                action=AuditAction.TASK_CREATED,
                resource_type=TASK_RESOURCE,
                resource_id=task.id,
                user_id=created_by,
                correlation_id=correlation_id,
            )
        )
        publish_after_commit(self._notifications, notice_keys, correlation_id)
        return CreateTaskResult(task, created=True)
