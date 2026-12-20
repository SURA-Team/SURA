"""Reconciliacao do responsavel inativado ou transferido (SPEC-035, T077; D10, DEC-035).

Nao ha mensageria (HLD, secao 5.4): a rotina `tasks-assignee-reconciliation` compara as
tarefas abertas com o diretorio de Usuarios a cada ciclo. Uma passagem tem duas fases:

1. **Leitura**, sem mudar nada: as tarefas abertas e nao excluidas; os responsaveis
   distintos e, nas que nao sao lembrete, tambem quem criou, de 100 em 100, em
   `lookupUserDirectory`; o gestor do responsavel inativado e, so quando quem criou
   tambem esta inativo, o de quem criou (`resolveOrganizationalManager`); e a situacao
   dos gestores. Na devolvida, sem responsavel, conta so quem criou (SPEC-036, D13).
   Falha de Usuarios ou de Estrutura encerra a passagem aqui, sem mudar
   nada (`DependencyUnavailableError`, codigo de saida 1).
2. **Troca**, uma transacao por tarefa, com `SELECT ... FOR UPDATE`: a regra pura de
   `domain/reassignment.py`, o item do historico (`actor_type = system`) e, depois do
   commit, o evento de auditoria. A troca do responsavel e a exclusao do lembrete somam 1 a
   `version`; a atualizacao so da propriedade e do setor guardados nao soma, porque eles
   nao aparecem na resposta (SPEC-036, D4 e D19).

A tarefa que mudou entre as duas fases fica para a passagem seguinte. O colaborador que
nao volta do diretorio (sem cadastro) tambem: a tarefa nao muda.

A troca do responsavel grava, na mesma transacao, o pedido de envio do aviso de atribuicao
ao novo responsavel, sem autor, e arma de novo os avisos de prazo, que passam a ir para ele
(SPEC-037, cenario 2.1 e caso de borda do responsavel transferido; D5).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from datetime import datetime
from uuid import uuid4

from tasks_api.application.create_task import TASK_RESOURCE, utc_now
from tasks_api.application.notice_publisher import publish_after_commit, stage_notices
from tasks_api.application.ports.audit_trail import AuditTrail
from tasks_api.application.ports.notification_outbox import (
    ImmediateNotificationPublishing,
)
from tasks_api.application.ports.organizational_manager import OrganizationalManagers
from tasks_api.application.ports.repositories import UnitOfWork
from tasks_api.application.ports.user_directory import LOOKUP_MAX_IDS, UserDirectory
from tasks_api.domain.audit import AuditAction, AuditEvent
from tasks_api.domain.deadline_notices import rearm_if_needed
from tasks_api.domain.history import (
    ActorType,
    HistoryAction,
    HistoryEntry,
    assignee_changes,
    change,
)
from tasks_api.domain.reassignment import (
    Person,
    Reassignment,
    ReassignmentKind,
    decide_reassignment,
    decide_returned,
)
from tasks_api.domain.task import Task
from tasks_api.domain.task_notices import system_assignment_notices

# Propriedade e setor guardados, e de quem se procura o gestor (DEC-093).
ManagerKey = tuple[str, str | None, str]


@dataclass(frozen=True, slots=True)
class ReconciliationReport:
    """Resumo da passagem, impresso em JSON pela rotina."""

    checked_tasks: int = 0
    reassigned: int = 0
    deleted: int = 0
    links_updated: int = 0
    skipped_changed: int = 0
    unknown_people: tuple[str, ...] = ()
    without_active_owner: tuple[str, ...] = ()


@dataclass(slots=True)
class _Counters:
    reassigned: int = 0
    deleted: int = 0
    links_updated: int = 0
    skipped_changed: int = 0
    without_active_owner: list[str] = field(default_factory=list)
    notice_keys: list[str] = field(default_factory=list)


class ReconcileAssignees:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        audit_trail: AuditTrail,
        users: UserDirectory,
        managers: OrganizationalManagers,
        *,
        now: Callable[[], datetime] = utc_now,
        notifications: ImmediateNotificationPublishing | None = None,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._audit_trail = audit_trail
        self._users = users
        self._managers = managers
        self._now = now
        self._notifications = notifications

    def run_pass(self, correlation_id: str | None) -> ReconciliationReport:
        # Fase 1: leitura. Qualquer `DependencyUnavailableError` sobe sem mudar nada.
        with self._unit_of_work() as repositories:
            tasks = repositories.tasks.list_open()
        people = self._lookup(_people_of(tasks), correlation_id)
        resolutions = self._resolve_managers(tasks, people, correlation_id)
        manager_ids = {manager for manager in resolutions.values() if manager is not None}
        people.update(self._lookup(manager_ids - set(people), correlation_id))

        # Fase 2: troca, uma transacao por tarefa.
        counters = _Counters()
        unknown: set[str] = set()
        for task in tasks:
            decision = self._decide(task, people, resolutions, unknown)
            if decision is None or decision.kind is ReassignmentKind.NONE:
                if decision is not None and decision.warning is not None:
                    counters.without_active_owner.append(task.id)
                continue
            self._apply(task, decision, counters, correlation_id)
        # Um envio so no fim: com o Servico de Notificacoes lento, a passagem nao espera por
        # tarefa.
        publish_after_commit(self._notifications, counters.notice_keys, correlation_id)

        return ReconciliationReport(
            checked_tasks=len(tasks),
            reassigned=counters.reassigned,
            deleted=counters.deleted,
            links_updated=counters.links_updated,
            skipped_changed=counters.skipped_changed,
            unknown_people=tuple(sorted(unknown)),
            without_active_owner=tuple(counters.without_active_owner),
        )

    def _lookup(self, ids: Iterable[str], correlation_id: str | None) -> dict[str, Person]:
        unique = sorted(set(ids))
        people: dict[str, Person] = {}
        for start in range(0, len(unique), LOOKUP_MAX_IDS):
            chunk = unique[start : start + LOOKUP_MAX_IDS]
            for entry in self._users.lookup(chunk, correlation_id):
                people[entry.id] = Person(
                    id=entry.id,
                    active=entry.active,
                    property_id=entry.property_id if entry.active else None,
                    sector_id=entry.sector_id if entry.active else None,
                )
        return people

    def _resolve_managers(
        self, tasks: list[Task], people: dict[str, Person], correlation_id: str | None
    ) -> dict[ManagerKey, str | None]:
        """Gestores so das tarefas de outra pessoa com o responsavel inativado e das
        devolvidas com quem criou inativado."""

        keys: list[ManagerKey] = []
        for task in tasks:
            creator = people.get(task.created_by)
            if task.assignee_id is None:
                if creator is not None and not creator.active:
                    keys.extend(_creator_key(task))
                continue
            assignee = people.get(task.assignee_id)
            if task.reminder or assignee is None or assignee.active or creator is None:
                continue
            if task.assignee_property_id is not None:
                keys.append(
                    (task.assignee_property_id, task.assignee_sector_id, task.assignee_id)
                )
            # DEC-035: o gestor de quem criou so quando os dois estao inativos.
            if not creator.active:
                keys.extend(_creator_key(task))

        resolutions: dict[ManagerKey, str | None] = {}
        for key in dict.fromkeys(keys):
            resolutions[key] = self._managers.resolve(*key, correlation_id).manager_id
        return resolutions

    def _decide(
        self,
        task: Task,
        people: dict[str, Person],
        resolutions: dict[ManagerKey, str | None],
        unknown: set[str],
    ) -> Reassignment | None:
        missing = _people_of([task]) - set(people)
        if missing:
            unknown.update(missing)
            return None

        creator = people[task.created_by]
        creator_manager = _manager(
            resolutions,
            people,
            task.created_by_property_id,
            task.created_by_sector_id,
            task.created_by,
        )
        if task.assignee_id is None:
            return decide_returned(
                task, creator=creator, creator_manager=creator_manager, now=self._now()
            )
        return decide_reassignment(
            task,
            assignee=people[task.assignee_id],
            creator=creator,
            assignee_manager=_manager(
                resolutions,
                people,
                task.assignee_property_id,
                task.assignee_sector_id,
                task.assignee_id,
            ),
            creator_manager=creator_manager,
            now=self._now(),
        )

    def _apply(
        self,
        task: Task,
        decision: Reassignment,
        counters: _Counters,
        correlation_id: str | None,
    ) -> None:
        with self._unit_of_work() as repositories:
            current = repositories.tasks.get_for_update(task.id)
            # A etapa do aviso de prazo que a rotina avancou depois da leitura nao e mudanca
            # da tarefa, e a gravacao mantem a do banco (SPEC-037, D7).
            if current is None or replace(
                current, deadline_notice_stage=task.deadline_notice_stage
            ) != task:
                # Mudou desde a leitura: fica para a passagem seguinte.
                counters.skipped_changed += 1
                return
            updated = decision.task
            if decision.kind is not ReassignmentKind.UPDATE_LINKS:
                updated = replace(updated, version=current.version + 1)
            updated = rearm_if_needed(current, updated, updated.updated_at)
            repositories.tasks.update(updated)
            entry = _history_entry(decision, correlation_id)
            if entry is not None:
                repositories.history.add(entry)
            notice_keys = stage_notices(
                repositories.outbox,
                system_assignment_notices(current, updated),
                updated.updated_at,
            )
        counters.notice_keys.extend(notice_keys)

        if decision.kind is ReassignmentKind.UPDATE_LINKS:
            counters.links_updated += 1
            return
        if decision.kind is ReassignmentKind.DELETE_REMINDER:
            counters.deleted += 1
        else:
            counters.reassigned += 1
        self._audit_trail.record(_audit_event(decision, correlation_id))


def _people_of(tasks: list[Task]) -> set[str]:
    """Os responsaveis e, nas que nao sao lembrete (a devolvida nao e), quem criou."""

    ids = {task.assignee_id for task in tasks if task.assignee_id is not None}
    ids.update(task.created_by for task in tasks if not task.reminder)
    return ids


def _creator_key(task: Task) -> list[ManagerKey]:
    """Propriedade e setor guardados de quem criou; vazio sem propriedade guardada."""

    if task.created_by_property_id is None:
        return []
    return [(task.created_by_property_id, task.created_by_sector_id, task.created_by)]


def _manager(
    resolutions: dict[ManagerKey, str | None],
    people: dict[str, Person],
    property_id: str | None,
    sector_id: str | None,
    user_id: str,
) -> Person | None:
    if property_id is None:
        return None
    manager_id = resolutions.get((property_id, sector_id, user_id))
    if manager_id is None:
        return None
    # Gestor sem cadastro em Usuarios: tratado como inativo.
    return people.get(manager_id, Person(manager_id, active=False))


def _history_entry(decision: Reassignment, correlation_id: str | None) -> HistoryEntry | None:
    task = decision.task
    if decision.kind is ReassignmentKind.CHANGE_ASSIGNEE:
        # O responsavel anterior e nulo quando a tarefa estava devolvida.
        return HistoryEntry(
            task_id=task.id,
            action=HistoryAction.ASSIGNEE_CHANGED_BY_SYSTEM,
            actor_type=ActorType.SYSTEM,
            occurred_at=task.updated_at,
            changes=assignee_changes(decision.previous_assignee_id, task.assignee_id),
            reason=decision.reason,
            correlation_id=correlation_id,
        )
    if decision.kind is ReassignmentKind.DELETE_REMINDER:
        assert task.deleted_at is not None
        return HistoryEntry(
            task_id=task.id,
            action=HistoryAction.DELETED_BY_SYSTEM,
            actor_type=ActorType.SYSTEM,
            occurred_at=task.deleted_at,
            changes=(change("deletedAt", None, task.deleted_at.isoformat()),),
            reason=decision.reason,
            correlation_id=correlation_id,
        )
    # Propriedade e setor guardados: sem historico (D10).
    return None


def _audit_event(decision: Reassignment, correlation_id: str | None) -> AuditEvent:
    task = decision.task
    assert decision.reason is not None
    if decision.kind is ReassignmentKind.DELETE_REMINDER:
        return AuditEvent(
            event_id=str(uuid4()),
            action=AuditAction.REMINDER_DELETED_BY_SYSTEM,
            resource_type=TASK_RESOURCE,
            resource_id=task.id,
            user_id=None,
            correlation_id=correlation_id,
            metadata={"reason": decision.reason.value, "assigneeId": task.assignee_id},
        )
    return AuditEvent(
        event_id=str(uuid4()),
        action=AuditAction.TASK_ASSIGNEE_CHANGED_BY_SYSTEM,
        resource_type=TASK_RESOURCE,
        resource_id=task.id,
        user_id=None,
        correlation_id=correlation_id,
        metadata={
            "reason": decision.reason.value,
            "previousAssigneeId": decision.previous_assignee_id,
            "newAssigneeId": task.assignee_id,
        },
    )
