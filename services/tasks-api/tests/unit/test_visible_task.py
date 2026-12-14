"""Leitura com a regra de quem ve a tarefa (SPEC-036, T076; D21 e ADR-047)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest
from memory_uow import MemoryUnitOfWork

from tasks_api.application.errors import TaskNotFoundError
from tasks_api.application.visible_task import read_visible_task
from tasks_api.domain.audit import AuditAction
from tasks_api.domain.permissions import Principal
from tasks_api.domain.task import Task, new_task
from tasks_api.infrastructure.audit import InMemoryAuditTrail

NOW = datetime(2026, 12, 8, 15, 0, tzinfo=UTC)


class Scenario:
    def __init__(self) -> None:
        self.uow = MemoryUnitOfWork()
        self.audit = InMemoryAuditTrail()
        self.task = new_task(
            task_id="t-1",
            title="Repor toalhas",
            created_by="ana",
            assignee_id="bruno",
            idempotency_key="k",
            now=NOW,
        )
        self.put()

    def put(self, **changes: object) -> None:
        self.task = replace(self.task, **changes)  # type: ignore[arg-type]
        self.uow.tasks.rows["t-1"] = self.task

    def read(self, user_id: str | None, task_id: str = "t-1") -> Task:
        return read_visible_task(
            self.uow, self.audit, Principal(user_id, ()), task_id, correlation_id="c-1"
        )


@pytest.fixture
def scenario() -> Scenario:
    return Scenario()


@pytest.mark.parametrize("viewer", ["ana", "bruno"])
def test_quem_criou_e_o_responsavel_veem(scenario: Scenario, viewer: str) -> None:
    assert scenario.read(viewer) == scenario.task
    assert scenario.audit.list_events() == []


def test_terceiro_nao_ve_e_a_recusa_vai_para_a_auditoria(scenario: Scenario) -> None:
    with pytest.raises(TaskNotFoundError):
        scenario.read("carla")

    [event] = scenario.audit.list_events()
    assert event.action is AuditAction.TASK_ACCESS_DENIED
    assert (event.resource_id, event.user_id, event.correlation_id) == ("t-1", "carla", "c-1")
    assert event.success is False


def test_inexistente_e_excluida_nao_geram_evento(scenario: Scenario) -> None:
    with pytest.raises(TaskNotFoundError):
        scenario.read("ana", "t-404")

    scenario.put(deleted_at=NOW, deletion_reason="deleted_by_creator")
    with pytest.raises(TaskNotFoundError):
        scenario.read("ana")

    assert scenario.audit.list_events() == []


def test_devolvida_so_quem_criou_ve(scenario: Scenario) -> None:
    scenario.put(
        assignee_id=None, returned_by="bruno", returned_at=NOW, return_reason="Estou de folga"
    )

    assert scenario.read("ana") == scenario.task
    with pytest.raises(TaskNotFoundError):
        scenario.read("bruno")
    assert [event.user_id for event in scenario.audit.list_events()] == ["bruno"]


def test_sem_usuario_ninguem_ve_nem_a_devolvida(scenario: Scenario) -> None:
    # O responsavel nulo da devolvida nao casa com a falta de usuario.
    scenario.put(
        assignee_id=None, returned_by="bruno", returned_at=NOW, return_reason="Estou de folga"
    )

    with pytest.raises(TaskNotFoundError):
        scenario.read(None)
