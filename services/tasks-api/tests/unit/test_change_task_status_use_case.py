"""Caso de uso `ChangeTaskStatus` (SPEC-036, T036; D4, D7 e D12)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import timedelta
from typing import Any

import pytest
from memory_uow import MemoryUnitOfWork
from stored_tasks import NOW, RETURNED_BY_BRUNO, build_task

from tasks_api.application.change_task_status import ChangeTaskStatus
from tasks_api.application.errors import (
    PreconditionFailedError,
    PreconditionRequiredError,
    TaskActionNotAllowedError,
    TaskNotFoundError,
)
from tasks_api.domain.audit import AuditAction
from tasks_api.domain.history import ActorType, HistoryAction
from tasks_api.domain.permissions import Principal
from tasks_api.domain.task import Task, TaskStatus
from tasks_api.infrastructure.audit import InMemoryAuditTrail

LATER = NOW + timedelta(hours=1)
TODO, IN_PROGRESS, DONE = TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.DONE


class Scenario:
    def __init__(self) -> None:
        self.uow = MemoryUnitOfWork()
        self.audit = InMemoryAuditTrail()
        self.task = build_task()
        self.put()

    def put(self, **changes: Any) -> None:
        self.task = replace(self.task, **changes)
        self.uow.tasks.rows[self.task.id] = self.task

    @property
    def stored(self) -> Task:
        return self.uow.tasks.rows[self.task.id]

    def change(self, user_id: str, target: TaskStatus, version: int | None = 1) -> Task:
        return ChangeTaskStatus(self.uow, self.audit, now=lambda: LATER)(
            Principal(user_id, ()),
            self.task.id,
            target,
            expected_version=version,
            correlation_id="c-1",
        )

    def before_saving(self, action: Callable[[], None]) -> None:
        """Roda `action` entre a leitura e a gravacao: o pedido concorrente."""

        original = self.uow.tasks.save_if_version

        def save(task: Task, expected_version: int) -> Task:
            action()
            return original(task, expected_version)

        self.uow.tasks.save_if_version = save  # type: ignore[method-assign]

    def assert_nothing_changed(self) -> None:
        assert self.stored == self.task
        assert self.uow.history.entries == []
        assert [e for e in self.audit.list_events() if e.success] == []


@pytest.fixture
def scenario() -> Scenario:
    return Scenario()


@pytest.mark.parametrize("actor", ["ana", "bruno"])
def test_concluir_grava_data_historico_e_auditoria(scenario: Scenario, actor: str) -> None:
    saved = scenario.change(actor, DONE)

    assert saved == scenario.stored
    assert saved == replace(
        scenario.task, status=DONE, completed_at=LATER, updated_at=LATER, version=2
    )
    [entry] = scenario.uow.history.entries
    assert (entry.action, entry.actor_type, entry.actor_id) == (
        HistoryAction.STATUS_CHANGED,
        ActorType.USER,
        actor,
    )
    assert (entry.task_id, entry.occurred_at, entry.correlation_id) == (saved.id, LATER, "c-1")
    assert entry.changes == (
        {"field": "status", "from": "todo", "to": "done"},
        {"field": "completedAt", "from": None, "to": LATER.isoformat()},
    )
    [event] = scenario.audit.list_events()
    assert event.action is AuditAction.TASK_STATUS_CHANGED
    assert (event.resource_id, event.user_id, event.correlation_id) == (saved.id, actor, "c-1")
    assert event.metadata == {}


@pytest.mark.parametrize("actor", ["ana", "bruno"])
def test_reabrir_limpa_a_data_de_conclusao(scenario: Scenario, actor: str) -> None:
    scenario.put(status=DONE, completed_at=NOW, version=4)

    saved = scenario.change(actor, TODO, 4)

    assert (saved.status, saved.completed_at, saved.version) == (TODO, None, 5)
    assert scenario.uow.history.entries[0].changes == (
        {"field": "status", "from": "done", "to": "todo"},
        {"field": "completedAt", "from": NOW.isoformat(), "to": None},
    )


def test_andamento_nao_mexe_na_conclusao(scenario: Scenario) -> None:
    assert scenario.change("bruno", IN_PROGRESS).status is IN_PROGRESS
    back = scenario.change("bruno", TODO, 2)

    assert (back.status, back.completed_at, back.version) == (TODO, None, 3)
    assert [len(entry.changes) for entry in scenario.uow.history.entries] == [1, 1]


def test_quem_criou_conclui_a_devolvida_que_segue_devolvida(scenario: Scenario) -> None:
    scenario.put(**RETURNED_BY_BRUNO)

    saved = scenario.change("ana", DONE)

    assert (saved.status, saved.assignee_id, saved.returned_by) == (DONE, None, "bruno")


@pytest.mark.parametrize(
    ("actor", "current", "target"),
    [("ana", TODO, IN_PROGRESS), ("bruno", DONE, IN_PROGRESS), ("ana", IN_PROGRESS, TODO)],
)
def test_transicao_que_nao_cabe_e_recusada(
    scenario: Scenario, actor: str, current: TaskStatus, target: TaskStatus
) -> None:
    scenario.put(status=current, completed_at=NOW if current is DONE else None)

    with pytest.raises(TaskActionNotAllowedError):
        scenario.change(actor, target)

    scenario.assert_nothing_changed()


@pytest.mark.parametrize("version", [None, 0, 1, 3])
def test_mesmo_status_devolve_a_tarefa_sem_gravar(
    scenario: Scenario, version: int | None
) -> None:
    scenario.put(status=DONE, completed_at=NOW, version=3)

    assert scenario.change("bruno", DONE, version) == scenario.task

    scenario.assert_nothing_changed()


def test_sem_versao_pede_o_if_match(scenario: Scenario) -> None:
    with pytest.raises(PreconditionRequiredError):
        scenario.change("bruno", DONE, None)

    scenario.assert_nothing_changed()


def test_versao_antiga_com_outro_status_e_recusada(scenario: Scenario) -> None:
    scenario.put(status=IN_PROGRESS, version=2)

    with pytest.raises(PreconditionFailedError):
        scenario.change("ana", DONE, 1)

    scenario.assert_nothing_changed()


def test_terceiro_nao_encontra_a_tarefa(scenario: Scenario) -> None:
    with pytest.raises(TaskNotFoundError):
        scenario.change("carla", DONE)

    scenario.assert_nothing_changed()
    assert [e.action for e in scenario.audit.list_events()] == [AuditAction.TASK_ACCESS_DENIED]


# O pedido concorrente grava entre a leitura e a gravacao deste (D4).


def test_toque_duplo_simultaneo_devolve_a_conclusao_do_outro(scenario: Scenario) -> None:
    winner = replace(scenario.task, status=DONE, completed_at=NOW, version=2)
    scenario.before_saving(lambda: scenario.put(status=DONE, completed_at=NOW, version=2))

    assert scenario.change("bruno", DONE) == winner

    scenario.assert_nothing_changed()


def test_outra_mudanca_no_meio_e_versao_divergente(scenario: Scenario) -> None:
    scenario.before_saving(lambda: scenario.put(title="Repor lencois", version=2))

    with pytest.raises(PreconditionFailedError):
        scenario.change("bruno", DONE)

    scenario.assert_nothing_changed()


def test_quem_deixou_de_ver_no_meio_nao_encontra(scenario: Scenario) -> None:
    scenario.before_saving(lambda: scenario.put(assignee_id="carla", version=2))

    with pytest.raises(TaskNotFoundError):
        scenario.change("bruno", DONE)

    scenario.assert_nothing_changed()
