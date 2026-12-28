"""Caso de uso `DeleteTask` (SPEC-036, T065; D9, D12 e D25)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import timedelta
from typing import Any

import pytest
from memory_uow import MemoryUnitOfWork
from stored_tasks import NOW, RETURNED_BY_BRUNO, build_task

from tasks_api.application.delete_task import DeleteTask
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


class Scenario:
    """Um lembrete de "ana", ate o teste mudar a tarefa com `put`."""

    def __init__(self) -> None:
        self.uow = MemoryUnitOfWork()
        self.audit = InMemoryAuditTrail()
        self.task = build_task(assignee_id="ana")
        self.put()

    def put(self, **changes: Any) -> None:
        self.task = replace(self.task, **changes)
        self.uow.tasks.rows[self.task.id] = self.task

    @property
    def stored(self) -> Task:
        return self.uow.tasks.rows[self.task.id]

    def delete(self, user_id: str = "ana", version: int | None = 1) -> None:
        DeleteTask(self.uow, self.audit, now=lambda: LATER)(
            Principal(user_id, ()),
            self.task.id,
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


# O concluido tambem se exclui (FR-010).
@pytest.mark.parametrize(
    "changes",
    [{}, {"status": TaskStatus.DONE, "completed_at": NOW}],
    ids=["aberto", "concluido"],
)
def test_cenario_5_1_exclui_com_historico_e_auditoria(
    scenario: Scenario, changes: dict[str, Any]
) -> None:
    scenario.put(**changes)

    scenario.delete()

    assert scenario.stored == replace(
        scenario.task,
        deleted_at=LATER,
        deletion_reason="deleted_by_creator",
        updated_at=LATER,
        version=2,
    )
    [entry] = scenario.uow.history.entries
    assert (entry.action, entry.actor_type, entry.actor_id, entry.occurred_at) == (
        HistoryAction.DELETED,
        ActorType.USER,
        "ana",
        LATER,
    )
    assert (entry.reason, entry.correlation_id) == (None, "c-1")
    assert entry.changes == ({"field": "deletedAt", "from": None, "to": LATER.isoformat()},)
    [event] = scenario.audit.list_events()
    assert event.action is AuditAction.REMINDER_DELETED
    assert (event.resource_id, event.user_id, event.correlation_id) == (
        scenario.task.id,
        "ana",
        "c-1",
    )
    assert event.metadata == {}


@pytest.mark.parametrize(
    ("user_id", "changes"),
    [
        ("ana", {"assignee_id": "bruno"}),
        ("bruno", {"assignee_id": "bruno"}),
        ("ana", RETURNED_BY_BRUNO),
    ],
    ids=["quem-criou", "responsavel", "devolvida"],
)
def test_cenario_5_3_tarefa_atribuida_nao_se_exclui(
    scenario: Scenario, user_id: str, changes: dict[str, Any]
) -> None:
    scenario.put(**changes)

    # O 409 vem antes da versao divergente (D25).
    with pytest.raises(TaskActionNotAllowedError):
        scenario.delete(user_id, version=7)

    scenario.assert_nothing_changed()


def test_terceiro_nao_encontra(scenario: Scenario) -> None:
    with pytest.raises(TaskNotFoundError):
        scenario.delete("carla")

    scenario.assert_nothing_changed()


def test_lembrete_ja_excluido_nao_e_encontrado(scenario: Scenario) -> None:
    scenario.put(deleted_at=NOW, deletion_reason="deleted_by_creator", version=2)

    with pytest.raises(TaskNotFoundError):
        scenario.delete(version=2)

    scenario.assert_nothing_changed()


@pytest.mark.parametrize("assignee_id", ["ana", "bruno"])
def test_sem_versao_pede_o_if_match(scenario: Scenario, assignee_id: str) -> None:
    scenario.put(assignee_id=assignee_id)

    with pytest.raises(PreconditionRequiredError):
        scenario.delete(version=None)

    scenario.assert_nothing_changed()


def test_versao_antiga_e_recusada(scenario: Scenario) -> None:
    scenario.put(version=2)

    with pytest.raises(PreconditionFailedError):
        scenario.delete(version=1)

    scenario.assert_nothing_changed()


def test_mudanca_no_meio_e_versao_divergente(scenario: Scenario) -> None:
    scenario.before_saving(lambda: scenario.put(title="Outro", version=2))

    with pytest.raises(PreconditionFailedError):
        scenario.delete()

    scenario.assert_nothing_changed()


def test_excluido_no_meio_nao_e_encontrado(scenario: Scenario) -> None:
    scenario.before_saving(
        lambda: scenario.put(deleted_at=NOW, deletion_reason="deleted_by_creator", version=2)
    )

    with pytest.raises(TaskNotFoundError):
        scenario.delete()

    scenario.assert_nothing_changed()
