"""Caso de uso e rotina da reconciliacao, em memoria (SPEC-035, T079; D10).

Nome diferente do teste de integracao, `test_reconcile_assignees.py`, porque o pytest
nao coleta dois modulos com o mesmo nome.

Usuarios ou Estrutura Organizacional indisponivel: nada muda, e a rotina sai com 1.
"""

from __future__ import annotations

import json
import logging
from dataclasses import replace
from datetime import UTC, datetime

import pytest
from memory_uow import MemoryUnitOfWork
from stubs import FakeManagers, FakeUsers

from tasks_api.application.errors import DependencyUnavailableError
from tasks_api.application.reconcile_assignees import ReconcileAssignees
from tasks_api.domain.audit import AuditAction
from tasks_api.domain.history import ActorType, HistoryAction, HistoryReason
from tasks_api.domain.task import Task, TaskStatus
from tasks_api.infrastructure.audit import InMemoryAuditTrail
from tasks_api.jobs import reconcile_assignees as job

CREATED = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
NOW = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)


def _task(
    number: int,
    created_by: str,
    assignee_id: str,
    *,
    property_id: str = "p-1",
    status: TaskStatus = TaskStatus.TODO,
) -> Task:
    return Task(
        id=f"00000000-0000-0000-0000-{number:012d}",
        title="Repor toalhas",
        status=status,
        created_by=created_by,
        assignee_id=assignee_id,
        idempotency_key=f"chave-{number}",
        created_at=CREATED,
        updated_at=CREATED,
        assignee_property_id=property_id,
        assignee_sector_id="s-1",
        created_by_property_id="p-1",
        created_by_sector_id="s-1",
    )


class Scenario:
    def __init__(self) -> None:
        self.uow = MemoryUnitOfWork()
        self.audit = InMemoryAuditTrail()
        self.users = FakeUsers()
        self.managers = FakeManagers()
        self.use_case = ReconcileAssignees(
            self.uow, self.audit, self.users, self.managers, now=lambda: NOW
        )

    def add(self, *tasks: Task) -> None:
        for task in tasks:
            self.uow.tasks.rows[task.id] = task

    def task(self, number: int) -> Task:
        return self.uow.tasks.rows[f"00000000-0000-0000-0000-{number:012d}"]


@pytest.fixture
def scenario() -> Scenario:
    s = Scenario()
    s.users.put("ana", property_id="p-1", sector_id="s-1")
    s.users.put("bruno", "inactive", property_id="p-1", sector_id="s-1")
    s.users.put("gestora", property_id="p-1", sector_id="s-9")
    s.managers.by_property["p-1"] = "gestora"
    s.add(
        _task(1, "ana", "bruno"),
        _task(2, "bruno", "bruno"),
        _task(3, "ana", "ana"),
    )
    return s


def test_passagem_troca_exclui_e_registra(scenario: Scenario) -> None:
    report = scenario.use_case.run_pass("c-1")

    assert scenario.task(1).assignee_id == "gestora"
    assert scenario.task(2).deleted_at == NOW
    assert scenario.task(3) == _task(3, "ana", "ana")
    assert (report.checked_tasks, report.reassigned, report.deleted) == (3, 1, 1)
    # A troca e a exclusao somam 1 a versao (SPEC-036, D4).
    assert [scenario.task(n).version for n in (1, 2, 3)] == [2, 2, 1]

    entries = scenario.uow.history.entries
    assert [(e.action, e.reason, e.actor_type) for e in entries] == [
        (
            HistoryAction.ASSIGNEE_CHANGED_BY_SYSTEM,
            HistoryReason.ASSIGNEE_INACTIVATED,
            ActorType.SYSTEM,
        ),
        (HistoryAction.DELETED_BY_SYSTEM, HistoryReason.ASSIGNEE_INACTIVATED, ActorType.SYSTEM),
    ]
    assert entries[0].changes == ({"field": "assigneeId", "from": "bruno", "to": "gestora"},)
    assert all(e.correlation_id == "c-1" and e.actor_id is None for e in entries)
    assert [e.action for e in scenario.audit.list_events()] == [
        AuditAction.TASK_ASSIGNEE_CHANGED_BY_SYSTEM,
        AuditAction.REMINDER_DELETED_BY_SYSTEM,
    ]
    assert scenario.audit.list_events()[0].metadata == {
        "reason": "assignee_inactivated",
        "previousAssigneeId": "bruno",
        "newAssigneeId": "gestora",
    }


def test_gestor_so_e_resolvido_para_o_responsavel_inativado(scenario: Scenario) -> None:
    scenario.use_case.run_pass(None)

    # So a tarefa 1; quem criou (ana) esta ativa, entao o gestor dela nao e pedido.
    assert scenario.managers.calls == [("p-1", "s-1", "bruno")]


def test_principal_do_setor_inativado_passa_ao_principal_da_propriedade(
    scenario: Scenario,
) -> None:
    # DEC-093: ele ainda consta como principal do setor, e nao e gestor de si mesmo.
    scenario.managers.by_sector[("p-1", "s-1")] = "bruno"

    scenario.use_case.run_pass(None)

    assert scenario.task(1).assignee_id == "gestora"


def test_usuarios_e_gestores_de_100_em_100() -> None:
    s = Scenario()
    for n in range(150):
        s.users.put(f"u-{n:03d}", property_id="p-1", sector_id="s-1")
        s.add(_task(n + 1, f"u-{n:03d}", f"u-{n:03d}"))

    s.use_case.run_pass(None)

    assert [len(ids) for ids in s.users.lookups] == [100, 50]


@pytest.mark.parametrize("dependency", ["users", "managers"])
def test_dependencia_indisponivel_nao_muda_nada(scenario: Scenario, dependency: str) -> None:
    before = dict(scenario.uow.tasks.rows)
    getattr(scenario, dependency).down = True

    with pytest.raises(DependencyUnavailableError):
        scenario.use_case.run_pass(None)

    assert scenario.uow.tasks.rows == before
    assert scenario.uow.history.entries == []
    assert scenario.audit.list_events() == []


def test_colaborador_sem_cadastro_deixa_a_tarefa_como_esta(scenario: Scenario) -> None:
    scenario.add(_task(4, "ana", "sumido"))

    report = scenario.use_case.run_pass(None)

    assert scenario.task(4).assignee_id == "sumido"
    assert report.unknown_people == ("sumido",)


def test_tarefa_que_mudou_desde_a_leitura_fica_para_a_proxima(scenario: Scenario) -> None:
    original = scenario.uow.tasks.get_for_update

    def changed(task_id: str) -> Task | None:
        task = original(task_id)
        return None if task is None else replace(task, title="Outro titulo")

    scenario.uow.tasks.get_for_update = changed  # type: ignore[method-assign]

    report = scenario.use_case.run_pass(None)

    assert report.skipped_changed == 2
    assert scenario.uow.history.entries == []


def test_etapa_do_aviso_de_prazo_avancada_depois_da_leitura_nao_pula_a_tarefa(
    scenario: Scenario,
) -> None:
    # A rotina de prazo grava a etapa sem somar a versao (SPEC-037, D7): isso nao e mudanca
    # da tarefa, e a reconciliacao segue.
    original = scenario.uow.tasks.get_for_update

    def advanced(task_id: str) -> Task | None:
        task = original(task_id)
        return None if task is None else replace(task, deadline_notice_stage=2)

    scenario.uow.tasks.get_for_update = advanced  # type: ignore[method-assign]

    report = scenario.use_case.run_pass(None)

    assert report.skipped_changed == 0
    assert scenario.uow.history.entries != []


def test_so_a_propriedade_e_o_setor_guardados_nao_somam_versao(scenario: Scenario) -> None:
    # SPEC-036, D19: a pessoa que esta editando nao recebe 412 por isso.
    scenario.uow.tasks.rows.clear()
    scenario.add(_task(3, "ana", "ana"))
    scenario.users.put("ana", property_id="p-1", sector_id="s-7")

    report = scenario.use_case.run_pass(None)

    assert report.links_updated == 1
    assert scenario.task(3).assignee_sector_id == "s-7"
    assert scenario.task(3).version == 1


def test_concluida_e_excluida_ficam_de_fora(scenario: Scenario) -> None:
    scenario.uow.tasks.rows.clear()
    scenario.add(_task(5, "ana", "bruno", status=TaskStatus.DONE))

    report = scenario.use_case.run_pass(None)

    assert report.checked_tasks == 0
    assert scenario.task(5).assignee_id == "bruno"


# --- Tarefa devolvida (SPEC-036, T055; D13 e D19) --------------------------------------------


def _returned(number: int, created_by: str) -> Task:
    return replace(
        _task(number, created_by, "carla"),
        assignee_id=None,
        assignee_property_id=None,
        assignee_sector_id=None,
        returned_by="carla",
        returned_at=CREATED,
        return_reason="Estou de folga",
    )


def test_devolvida_de_quem_foi_inativado_passa_ao_gestor(scenario: Scenario) -> None:
    scenario.uow.tasks.rows.clear()
    scenario.add(_returned(6, "bruno"))

    report = scenario.use_case.run_pass("c-1")

    task = scenario.task(6)
    assert (task.assignee_id, task.assignee_sector_id, task.version) == ("gestora", "s-9", 2)
    assert (task.returned_by, task.returned_at, task.return_reason) == (None, None, None)
    assert report.reassigned == 1
    # Quem devolveu nao e consultado: so quem criou e, depois, o gestor dele.
    assert scenario.users.lookups == [["bruno"], ["gestora"]]
    [entry] = scenario.uow.history.entries
    assert (entry.action, entry.reason, entry.actor_type) == (
        HistoryAction.ASSIGNEE_CHANGED_BY_SYSTEM,
        HistoryReason.CREATOR_INACTIVATED,
        ActorType.SYSTEM,
    )
    assert entry.changes == ({"field": "assigneeId", "from": None, "to": "gestora"},)
    [event] = scenario.audit.list_events()
    assert event.action is AuditAction.TASK_ASSIGNEE_CHANGED_BY_SYSTEM
    assert event.metadata == {
        "reason": "creator_inactivated",
        "previousAssigneeId": None,
        "newAssigneeId": "gestora",
    }


def test_devolvida_nao_atrapalha_o_passo_do_responsavel(scenario: Scenario) -> None:
    scenario.add(_returned(6, "ana"))

    report = scenario.use_case.run_pass(None)

    assert scenario.task(6) == _returned(6, "ana")
    assert scenario.task(1).assignee_id == "gestora"
    assert (report.checked_tasks, report.reassigned, report.unknown_people) == (4, 1, ())


def test_devolvida_de_quem_foi_transferido_so_muda_o_vinculo_guardado(
    scenario: Scenario,
) -> None:
    scenario.uow.tasks.rows.clear()
    scenario.add(_returned(6, "ana"))
    scenario.users.put("ana", property_id="p-2", sector_id="s-7")

    report = scenario.use_case.run_pass(None)

    assert scenario.task(6) == replace(
        _returned(6, "ana"), created_by_property_id="p-2", created_by_sector_id="s-7"
    )
    assert report.links_updated == 1
    assert scenario.managers.calls == []
    assert scenario.uow.history.entries == [] and scenario.audit.list_events() == []


def test_devolvida_de_quem_nao_tem_cadastro_fica_como_esta(scenario: Scenario) -> None:
    scenario.uow.tasks.rows.clear()
    scenario.add(_returned(6, "sumido"))

    report = scenario.use_case.run_pass(None)

    assert scenario.task(6) == _returned(6, "sumido")
    assert report.unknown_people == ("sumido",)


# --- Rotina ------------------------------------------------------------------------------


class Captured(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.records: list[dict[str, object]] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(json.loads(record.getMessage()))


def _logger() -> tuple[logging.Logger, Captured]:
    logger = logging.getLogger("test_reconcile_assignees")
    logger.handlers.clear()
    logger.propagate = False
    logger.setLevel(logging.INFO)
    handler = Captured()
    logger.addHandler(handler)
    return logger, handler


def test_rotina_imprime_o_resumo_e_sai_com_zero(scenario: Scenario) -> None:
    logger, captured = _logger()

    assert job.main(scenario.use_case, logger) == 0

    [summary] = captured.records
    assert summary["eventType"] == "tasks_assignee_reconciliation_finished"
    assert (summary["reassigned"], summary["deleted"]) == (1, 1)


def test_rotina_avisa_a_tarefa_sem_dono_ativo(scenario: Scenario) -> None:
    scenario.users.put("ana", "inactive")
    scenario.managers.by_property.clear()
    logger, captured = _logger()

    assert job.main(scenario.use_case, logger) == 0

    warnings = [r for r in captured.records if r["eventType"] == "task_without_active_owner"]
    assert [w["taskId"] for w in warnings] == [scenario.task(1).id]
    assert scenario.task(1).assignee_id == "bruno"


def test_rotina_avisa_a_devolvida_sem_gestor_ativo(scenario: Scenario) -> None:
    scenario.uow.tasks.rows.clear()
    scenario.add(_returned(6, "bruno"))
    scenario.managers.by_property.clear()
    logger, captured = _logger()

    assert job.main(scenario.use_case, logger) == 0

    warnings = [r for r in captured.records if r["eventType"] == "task_without_active_owner"]
    assert [w["taskId"] for w in warnings] == [scenario.task(6).id]
    assert scenario.task(6) == _returned(6, "bruno")
    assert scenario.uow.history.entries == []


@pytest.mark.parametrize(
    ("dependency", "name"), [("users", "users-api"), ("managers", "org-api")]
)
def test_rotina_sai_com_um_quando_a_dependencia_cai(
    scenario: Scenario, dependency: str, name: str
) -> None:
    getattr(scenario, dependency).down = True
    logger, captured = _logger()

    assert job.main(scenario.use_case, logger) == 1

    [failure] = captured.records
    assert failure["eventType"] == "tasks_assignee_reconciliation_failed"
    assert failure["dependency"] == name
