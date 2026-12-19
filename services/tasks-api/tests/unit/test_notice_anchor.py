"""Ancora e etapa dos avisos de prazo nos casos de uso (SPEC-037, T023; D5 e D7;
data-model.md, "Quando a ancora e a etapa mudam").

A ancora volta a "agora" e a etapa a zero quando a tarefa nasce, quando o prazo muda,
quando ela e reaberta e quando muda o responsavel. Titulo, descricao e andamento nao mexem
em nenhuma das duas. Nenhum dos dois campos soma a `version` alem da propria alteracao.
Os casos de uso tambem gravam os pedidos de envio dos avisos de mudanca (historia 2).
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date, timedelta

import pytest
from memory_uow import MemoryUnitOfWork
from stored_tasks import NOW, build_task
from stubs import FakeUsers

from tasks_api.application.change_task_status import ChangeTaskStatus
from tasks_api.application.create_task import CreateTask, CreateTaskCommand
from tasks_api.application.return_task import ReturnTask
from tasks_api.application.update_task import UpdateTask, UpdateTaskCommand
from tasks_api.domain.deadline_notices import DeadlineStage, needs_rearm
from tasks_api.domain.permissions import Principal
from tasks_api.domain.task import Task, TaskStatus
from tasks_api.domain.task_notices import (
    DUE_DATE_CHANGED,
    TASK_ASSIGNED,
    TASK_COMPLETED,
    TASK_REASSIGNED,
    TASK_RETURNED,
)
from tasks_api.infrastructure.audit import InMemoryAuditTrail

LATER = NOW + timedelta(hours=1)
# Avisos de prazo ja armados antes, com a vespera tratada.
ARMED = {"notice_anchor_at": NOW - timedelta(days=2), "deadline_notice_stage": 1}


class Scenario:
    def __init__(self, **changes: object) -> None:
        self.uow = MemoryUnitOfWork()
        self.audit = InMemoryAuditTrail()
        self.users = FakeUsers()
        for user in ("ana", "bruno", "carla"):
            self.users.put(user, property_id="p-1", sector_id="s-1")
        self.task = build_task(due_date=date(2026, 12, 10), **ARMED, **changes)
        self.uow.tasks.rows[self.task.id] = self.task

    @property
    def stored(self) -> Task:
        return self.uow.tasks.rows[self.task.id]

    def update(self, actor: str = "ana", **fields: object) -> Task:
        return UpdateTask(self.uow, self.audit, self.users, now=lambda: LATER)(
            Principal(actor, ()),
            self.task.id,
            UpdateTaskCommand(**fields),  # type: ignore[arg-type]
            expected_version=self.stored.version,
            correlation_id="c-1",
        )

    def status(self, actor: str, target: TaskStatus) -> Task:
        return ChangeTaskStatus(self.uow, self.audit, now=lambda: LATER)(
            Principal(actor, ()),
            self.task.id,
            target,
            expected_version=self.stored.version,
            correlation_id="c-1",
        )

    def outbox(self) -> list[tuple[str, str, str | None]]:
        return [
            (event.type, event.recipients[0].user_id, event.actor_id)
            for event in self.uow.outbox.events.values()
        ]


def _anchor(task: Task) -> tuple[object, int]:
    return task.notice_anchor_at, task.deadline_notice_stage


def test_tarefa_nova_arma_os_avisos_na_criacao_e_avisa_o_responsavel() -> None:
    uow = MemoryUnitOfWork()
    users = FakeUsers()
    users.put("ana", property_id="p-1", sector_id="s-1")
    users.put("bruno", property_id="p-1", sector_id="s-1")

    result = CreateTask(uow, InMemoryAuditTrail(), users, now=lambda: NOW)(
        Principal("ana", ()),
        CreateTaskCommand(
            title="Repor toalhas", idempotency_key="k-1", assignee_id="bruno"
        ),
        correlation_id="c-1",
    )

    assert _anchor(result.task) == (NOW, DeadlineStage.NONE)
    [event] = uow.outbox.events.values()
    assert (event.type, event.recipients[0].user_id, event.actor_id) == (
        TASK_ASSIGNED,
        "bruno",
        "ana",
    )


def test_lembrete_novo_nao_grava_aviso() -> None:
    uow = MemoryUnitOfWork()

    CreateTask(uow, InMemoryAuditTrail(), FakeUsers(), now=lambda: NOW)(
        Principal("ana", ()),
        CreateTaskCommand(title="Lembrete", idempotency_key="k-1"),
        correlation_id="c-1",
    )

    assert uow.outbox.events == {}


def test_cenario_1_7_mudar_o_prazo_rearma_e_avisa_o_responsavel() -> None:
    scenario = Scenario()

    saved = scenario.update(due_date=date(2026, 12, 20))

    assert _anchor(saved) == (LATER, DeadlineStage.NONE)
    # Uma alteracao, uma versao: o rearme nao soma outra.
    assert saved.version == 2
    assert scenario.outbox() == [(DUE_DATE_CHANGED, "bruno", "ana")]


def test_titulo_e_descricao_nao_mexem_na_ancora_nem_avisam() -> None:
    scenario = Scenario()

    saved = scenario.update(title="Outro titulo", description="Andar 2")

    assert _anchor(saved) == _anchor(scenario.task)
    assert scenario.outbox() == []


def test_trocar_o_responsavel_rearma_e_avisa_os_dois() -> None:
    scenario = Scenario()

    saved = scenario.update(assignee_id="carla")

    assert _anchor(saved) == (LATER, DeadlineStage.NONE)
    assert sorted(scenario.outbox()) == [
        (TASK_ASSIGNED, "carla", "ana"),
        (TASK_REASSIGNED, "bruno", "ana"),
    ]


def test_cenario_1_9_reabrir_rearma_sem_avisar() -> None:
    scenario = Scenario(status=TaskStatus.DONE, completed_at=NOW)

    saved = scenario.status("ana", TaskStatus.TODO)

    assert _anchor(saved) == (LATER, DeadlineStage.NONE)
    assert scenario.outbox() == []


def test_andamento_nao_mexe_na_ancora() -> None:
    scenario = Scenario()

    saved = scenario.status("bruno", TaskStatus.IN_PROGRESS)

    assert _anchor(saved) == _anchor(scenario.task)
    assert scenario.outbox() == []


def test_concluir_avisa_quem_criou_sem_rearmar() -> None:
    scenario = Scenario()

    saved = scenario.status("bruno", TaskStatus.DONE)

    assert _anchor(saved) == _anchor(scenario.task)
    assert scenario.outbox() == [(TASK_COMPLETED, "ana", "bruno")]


def test_devolver_avisa_quem_criou() -> None:
    scenario = Scenario()

    ReturnTask(scenario.uow, scenario.audit, now=lambda: LATER)(
        Principal("bruno", ()),
        scenario.task.id,
        "Estou de folga",
        expected_version=1,
        correlation_id="c-1",
    )

    assert scenario.outbox() == [(TASK_RETURNED, "ana", "bruno")]
    assert scenario.stored.assignee_id is None


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"assignee_id": "gestora"}, True),
        ({"assignee_id": None}, False),
        ({"assignee_property_id": "p-2"}, False),
        ({"due_time": None, "due_date": None}, True),
    ],
)
def test_transferencia_pela_reconciliacao_rearma(changes: dict, expected: bool) -> None:
    # Caso de borda do responsavel transferido: os avisos de prazo passam ao novo
    # responsavel a partir da troca; a devolucao (sem responsavel) nao precisa de ancora.
    before = build_task(due_date=date(2026, 12, 10))

    assert needs_rearm(before, replace(before, **changes)) is expected
