"""Caso de uso `UpdateTask` (SPEC-036, T047; D4, D6, D12 e D25).

Nome diferente do teste de integracao, `test_update_task.py`, porque o pytest nao coleta
dois modulos com o mesmo nome.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import date, time, timedelta
from typing import Any

import pytest
from memory_uow import MemoryUnitOfWork
from stored_tasks import NOW, RETURNED_BY_BRUNO, build_task
from stubs import FakeUsers

from tasks_api.application.errors import (
    DependencyUnavailableError,
    InvalidFieldError,
    PreconditionFailedError,
    PreconditionRequiredError,
    TaskActionNotAllowedError,
    TaskNotFoundError,
)
from tasks_api.application.update_task import UpdateTask, UpdateTaskCommand
from tasks_api.domain.audit import AuditAction
from tasks_api.domain.history import ActorType, HistoryAction
from tasks_api.domain.permissions import Principal
from tasks_api.domain.task import InvalidTaskFieldError, Task, TaskStatus
from tasks_api.infrastructure.audit import InMemoryAuditTrail

LATER = NOW + timedelta(hours=1)
DUE = {"due_date": date(2026, 12, 9), "due_time": time(14, 0)}


class Scenario:
    def __init__(self) -> None:
        self.uow = MemoryUnitOfWork()
        self.audit = InMemoryAuditTrail()
        self.users = FakeUsers()
        self.users.put("ana", property_id="p-1", sector_id="s-recepcao")
        self.users.put("bruno", property_id="p-1", sector_id="s-governanca")
        self.users.put("carla", property_id="p-1", sector_id="s-cozinha")
        self.users.put("de-fora", property_id="p-2", sector_id="s-1")
        self.users.put("inativo", "inactive", property_id="p-1")
        self.task = build_task(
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

    def update(self, user_id: str = "ana", version: int | None = 1, **fields: Any) -> Task:
        return UpdateTask(self.uow, self.audit, self.users, now=lambda: LATER)(
            Principal(user_id, ()),
            self.task.id,
            UpdateTaskCommand(**fields),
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


def test_cenario_3_2_edita_com_um_item_no_historico_e_auditoria(scenario: Scenario) -> None:
    saved = scenario.update(title="  Repor lencois ", description="Andar 3", **DUE)

    assert saved == scenario.stored
    assert saved == replace(
        scenario.task,
        title="Repor lencois",
        description="Andar 3",
        updated_at=LATER,
        version=2,
        # O prazo mudou: os avisos de prazo valem a partir da edicao (SPEC-037, D5).
        notice_anchor_at=LATER,
        **DUE,
    )
    [entry] = scenario.uow.history.entries
    assert (entry.action, entry.actor_type, entry.actor_id, entry.occurred_at) == (
        HistoryAction.UPDATED,
        ActorType.USER,
        "ana",
        LATER,
    )
    assert entry.correlation_id == "c-1"
    assert entry.changes == (
        {"field": "title", "from": "Repor toalhas", "to": "Repor lencois"},
        {"field": "description", "from": None, "to": "Andar 3"},
        {"field": "dueDate", "from": None, "to": "2026-12-09"},
        {"field": "dueTime", "from": None, "to": "14:00"},
    )
    [event] = scenario.audit.list_events()
    assert event.action is AuditAction.TASK_UPDATED
    assert (event.resource_id, event.user_id, event.correlation_id) == (saved.id, "ana", "c-1")
    assert event.metadata == {}
    # O responsavel nao mudou: Usuarios nao e consultado.
    assert scenario.users.lookups == []


def test_so_os_campos_enviados_mudam(scenario: Scenario) -> None:
    scenario.put(description="Andar 3", **DUE)

    saved = scenario.update(title="Outro")

    assert (saved.description, saved.due_date, saved.due_time) == ("Andar 3", *DUE.values())


# Prazo: as regras da criacao, com o que ja esta gravado.


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({"due_date": None}, (None, None)),
        ({"due_time": None}, (DUE["due_date"], None)),
        ({"due_time": time(0, 0)}, (DUE["due_date"], time(0, 0))),
        ({"due_date": date(2026, 12, 1)}, (date(2026, 12, 1), DUE["due_time"])),
    ],
    ids=["limpar-prazo-limpa-a-hora", "limpar-hora", "hora-com-prazo-gravado", "so-a-data"],
)
def test_prazo_e_hora(
    scenario: Scenario, fields: dict[str, Any], expected: tuple[Any, Any]
) -> None:
    scenario.put(**DUE)

    saved = scenario.update(**fields)

    assert (saved.due_date, saved.due_time) == expected


@pytest.mark.parametrize("stored", [{}, DUE], ids=["sem-prazo", "limpando-o-prazo"])
def test_hora_sem_prazo_e_recusada(scenario: Scenario, stored: dict[str, Any]) -> None:
    scenario.put(**stored)
    fields = {"due_time": time(9, 0)} | ({"due_date": None} if stored else {})

    with pytest.raises(InvalidTaskFieldError) as error:
        scenario.update(**fields)

    assert (error.value.field, error.value.reason) == ("dueTime", "due_time_without_date")
    scenario.assert_nothing_changed()


def test_cenario_3_7_titulo_vazio_e_recusado(scenario: Scenario) -> None:
    with pytest.raises(InvalidTaskFieldError) as error:
        scenario.update(title="   ", assignee_id="carla")

    assert (error.value.field, error.value.reason) == ("title", "required")
    assert scenario.users.lookups == []
    scenario.assert_nothing_changed()


# Responsavel (FR-008).


def test_cenario_3_4_troca_por_colega(scenario: Scenario) -> None:
    scenario.users.put("ana", property_id="p-1", sector_id="s-novo")

    saved = scenario.update(assignee_id="carla")

    assert scenario.users.lookups == [["ana", "carla"]]
    assert (saved.assignee_id, saved.assignee_property_id, saved.assignee_sector_id) == (
        "carla",
        "p-1",
        "s-cozinha",
    )
    assert saved.created_by_sector_id == "s-novo"
    assert scenario.uow.history.entries[0].changes == (
        {"field": "assigneeId", "from": "bruno", "to": "carla"},
    )


@pytest.mark.parametrize("assignee", ["de-fora", "inativo", "inexistente"])
def test_cenario_3_4_colega_inelegivel_com_a_mesma_razao(
    scenario: Scenario, assignee: str
) -> None:
    with pytest.raises(InvalidFieldError) as error:
        scenario.update(title="Outro", assignee_id=assignee)

    assert (error.value.field, error.value.reason) == ("assigneeId", "assignee_not_eligible")
    scenario.assert_nothing_changed()


def test_cenario_3_5_lembrete_com_colega_vira_tarefa(scenario: Scenario) -> None:
    scenario.put(assignee_id="ana")

    assert scenario.update(assignee_id="bruno").reminder is False


def test_cenario_3_6_escolher_a_si_mesmo_vira_lembrete(scenario: Scenario) -> None:
    saved = scenario.update(assignee_id="ana")

    assert saved.reminder is True
    assert (saved.assignee_property_id, saved.assignee_sector_id) == (None, None)
    assert scenario.users.lookups == []


@pytest.mark.parametrize("assignee", ["bruno", "ana"])
def test_escolher_responsavel_limpa_a_devolucao(scenario: Scenario, assignee: str) -> None:
    scenario.put(**RETURNED_BY_BRUNO)

    saved = scenario.update(assignee_id=assignee)

    assert saved.assignee_id == assignee
    assert (saved.returned_by, saved.returned_at, saved.return_reason) == (None, None, None)


def test_editar_a_devolvida_sem_escolher_responsavel_mantem_a_devolucao(
    scenario: Scenario,
) -> None:
    scenario.put(**RETURNED_BY_BRUNO)

    saved = scenario.update(title="Outro")

    assert (saved.assignee_id, saved.returned_by) == (None, "bruno")


def test_manter_o_responsavel_nao_consulta_usuarios(scenario: Scenario) -> None:
    # Nem quando ele deixou de poder receber tarefas.
    scenario.users.down = True

    saved = scenario.update(title="Outro", assignee_id="bruno")

    assert (saved.assignee_id, saved.assignee_sector_id) == ("bruno", "s-governanca")
    assert scenario.users.lookups == []


def test_usuarios_indisponivel_nao_grava_nada(scenario: Scenario) -> None:
    scenario.users.down = True

    with pytest.raises(DependencyUnavailableError):
        scenario.update(title="Outro", assignee_id="carla")

    scenario.assert_nothing_changed()


def test_concluida_aceita_a_edicao(scenario: Scenario) -> None:
    scenario.put(status=TaskStatus.DONE, completed_at=NOW)

    saved = scenario.update(title="Outro")

    assert (saved.status, saved.completed_at) == (TaskStatus.DONE, NOW)


# Recusas e concorrencia (D4 e D25).


def test_cenario_3_3_o_responsavel_nao_edita(scenario: Scenario) -> None:
    # O 409 vem antes do campo invalido e da versao divergente.
    with pytest.raises(TaskActionNotAllowedError):
        scenario.update("bruno", 7, title=" ")

    scenario.assert_nothing_changed()


def test_terceiro_nao_encontra_a_tarefa(scenario: Scenario) -> None:
    with pytest.raises(TaskNotFoundError):
        scenario.update("carla", title="Outro")

    scenario.assert_nothing_changed()


@pytest.mark.parametrize("user_id", ["ana", "bruno"])
def test_sem_versao_pede_o_if_match(scenario: Scenario, user_id: str) -> None:
    # Ate no pedido que nao muda nada, e antes do 409.
    with pytest.raises(PreconditionRequiredError):
        scenario.update(user_id, None, title=scenario.task.title)

    scenario.assert_nothing_changed()


@pytest.mark.parametrize("version", [0, 1, 3])
def test_os_mesmos_valores_devolvem_a_tarefa_sem_gravar(scenario: Scenario, version: int) -> None:
    scenario.put(version=3, **DUE)

    unchanged = scenario.update(
        version=version, title=" Repor toalhas ", description="", assignee_id="bruno", **DUE
    )

    assert unchanged == scenario.task
    scenario.assert_nothing_changed()


def test_versao_antiga_e_recusada_sem_consultar_usuarios(scenario: Scenario) -> None:
    scenario.put(version=2)

    with pytest.raises(PreconditionFailedError):
        scenario.update(version=1, assignee_id="carla")

    assert scenario.users.lookups == []
    scenario.assert_nothing_changed()


def test_mudanca_no_meio_e_versao_divergente(scenario: Scenario) -> None:
    scenario.before_saving(
        lambda: scenario.put(status=TaskStatus.DONE, completed_at=NOW, version=2)
    )

    with pytest.raises(PreconditionFailedError):
        scenario.update(title="Outro")

    scenario.assert_nothing_changed()


def test_lembrete_excluido_no_meio_nao_e_encontrado(scenario: Scenario) -> None:
    scenario.put(assignee_id="ana")
    scenario.before_saving(lambda: scenario.put(deleted_at=NOW, version=2))

    with pytest.raises(TaskNotFoundError):
        scenario.update(title="Outro")

    scenario.assert_nothing_changed()
