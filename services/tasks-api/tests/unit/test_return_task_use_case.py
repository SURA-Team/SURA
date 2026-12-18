"""Caso de uso `ReturnTask` (SPEC-036, T056; D5, D12 e D25).

Nome diferente do teste de integracao, `test_return_task.py`, porque o pytest nao coleta
dois modulos com o mesmo nome.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import timedelta
from typing import Any

import pytest
from memory_uow import MemoryUnitOfWork
from stored_tasks import NOW, RETURNED_BY_BRUNO, build_task

from tasks_api.application.errors import (
    PreconditionFailedError,
    PreconditionRequiredError,
    TaskActionNotAllowedError,
    TaskNotFoundError,
)
from tasks_api.application.return_task import ReturnTask
from tasks_api.domain.audit import AuditAction
from tasks_api.domain.history import ActorType, HistoryAction
from tasks_api.domain.permissions import Principal
from tasks_api.domain.task import InvalidTaskFieldError, Task, TaskStatus
from tasks_api.infrastructure.audit import InMemoryAuditTrail

LATER = NOW + timedelta(hours=1)


class Scenario:
    def __init__(self) -> None:
        self.uow = MemoryUnitOfWork()
        self.audit = InMemoryAuditTrail()
        self.task = build_task(
            status=TaskStatus.IN_PROGRESS,
            assignee_property_id="p-1",
            assignee_sector_id="s-governanca",
            created_by_property_id="p-1",
            created_by_sector_id="s-recepcao",
        )
        self.put()

    def put(self, **changes: Any) -> None:
        self.task = replace(self.task, **changes)
        self.uow.tasks.rows[self.task.id] = self.task

    @property
    def stored(self) -> Task:
        return self.uow.tasks.rows[self.task.id]

    def give_back(
        self, user_id: str = "bruno", reason: str = "Estou de folga", version: int | None = 1
    ) -> None:
        ReturnTask(self.uow, self.audit, now=lambda: LATER)(
            Principal(user_id, ()),
            self.task.id,
            reason,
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


def test_cenarios_4_1_e_4_6_devolve_com_historico_e_auditoria(scenario: Scenario) -> None:
    scenario.give_back(reason="  Estou de folga ")

    # A propriedade e o setor de quem criou ficam, para a reconciliacao (D13).
    assert scenario.stored == replace(
        scenario.task,
        status=TaskStatus.TODO,
        assignee_id=None,
        assignee_property_id=None,
        assignee_sector_id=None,
        returned_by="bruno",
        returned_at=LATER,
        return_reason="Estou de folga",
        updated_at=LATER,
        version=2,
    )
    [entry] = scenario.uow.history.entries
    assert (entry.action, entry.actor_type, entry.actor_id, entry.occurred_at) == (
        HistoryAction.RETURNED,
        ActorType.USER,
        "bruno",
        LATER,
    )
    assert (entry.reason, entry.correlation_id) == (None, "c-1")
    assert entry.changes == (
        {"field": "assigneeId", "from": "bruno", "to": None},
        {"field": "status", "from": "inProgress", "to": "todo"},
        {"field": "returnedById", "from": None, "to": "bruno"},
        {"field": "returnReason", "from": None, "to": "Estou de folga"},
    )
    [event] = scenario.audit.list_events()
    assert event.action is AuditAction.TASK_RETURNED
    assert (event.resource_id, event.user_id, event.correlation_id) == (
        scenario.task.id,
        "bruno",
        "c-1",
    )
    assert event.metadata == {}


@pytest.mark.parametrize(
    ("reason", "expected"), [("", "required"), ("  \n ", "required"), ("x" * 501, "invalid_format")]
)
def test_cenario_4_2_motivo_invalido(scenario: Scenario, reason: str, expected: str) -> None:
    with pytest.raises(InvalidTaskFieldError) as error:
        scenario.give_back(reason=reason)

    assert (error.value.field, error.value.reason) == ("reason", expected)
    scenario.assert_nothing_changed()


@pytest.mark.parametrize(
    ("user_id", "changes"),
    [
        ("ana", {}),
        ("ana", {"assignee_id": "ana"}),
        ("bruno", {"status": TaskStatus.DONE, "completed_at": NOW}),
        ("ana", RETURNED_BY_BRUNO),
    ],
    ids=["quem-criou", "lembrete", "concluida", "ja-devolvida"],
)
def test_cenario_4_7_devolucao_que_nao_cabe(
    scenario: Scenario, user_id: str, changes: dict[str, Any]
) -> None:
    scenario.put(**changes)

    # O 409 vem antes do motivo vazio e da versao divergente (D25).
    with pytest.raises(TaskActionNotAllowedError):
        scenario.give_back(user_id, reason=" ", version=7)

    scenario.assert_nothing_changed()


def test_terceiro_e_quem_ja_devolveu_nao_encontram(scenario: Scenario) -> None:
    with pytest.raises(TaskNotFoundError):
        scenario.give_back("carla")

    scenario.put(**RETURNED_BY_BRUNO)
    with pytest.raises(TaskNotFoundError):
        scenario.give_back("bruno")

    scenario.assert_nothing_changed()


@pytest.mark.parametrize("user_id", ["bruno", "ana"])
def test_sem_versao_pede_o_if_match(scenario: Scenario, user_id: str) -> None:
    with pytest.raises(PreconditionRequiredError):
        scenario.give_back(user_id, version=None)

    scenario.assert_nothing_changed()


def test_versao_antiga_e_recusada(scenario: Scenario) -> None:
    scenario.put(version=2)

    with pytest.raises(PreconditionFailedError):
        scenario.give_back(version=1)

    scenario.assert_nothing_changed()


def test_mudanca_no_meio_e_versao_divergente(scenario: Scenario) -> None:
    scenario.before_saving(lambda: scenario.put(title="Outro", version=2))

    with pytest.raises(PreconditionFailedError):
        scenario.give_back()

    scenario.assert_nothing_changed()


def test_quem_deixou_de_ver_no_meio_nao_encontra(scenario: Scenario) -> None:
    scenario.before_saving(lambda: scenario.put(assignee_id="carla", version=2))

    with pytest.raises(TaskNotFoundError):
        scenario.give_back()

    scenario.assert_nothing_changed()
