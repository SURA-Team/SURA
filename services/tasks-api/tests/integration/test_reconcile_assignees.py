"""Reconciliacao no banco (SPEC-035, T079; D10, DEC-035, FR-017, FR-018, cenario 4.3).

Rodam com `TASKS_TEST_POSTGRES_URL`. As tarefas sao criadas pela API; depois o diretorio
de Usuarios muda (inativacao ou transferencia) e a passagem roda uma vez.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from sqlalchemy import select
from stored_tasks import RETURNED_BY_BRUNO, read, store_one
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

from tasks_api.application.reconcile_assignees import (
    ReconcileAssignees,
    ReconciliationReport,
)
from tasks_api.domain.audit import AuditAction
from tasks_api.infrastructure.database.models import TaskHistoryModel, TaskModel
from tasks_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

pytestmark = requires_postgres

URL = "/api/v1/tasks"


@pytest.fixture
def team(tasks_app: TasksTestApp) -> TasksTestApp:
    tasks_app.users.put("ana", property_id="p-1", sector_id="s-recepcao")
    tasks_app.users.put("bruno", property_id="p-1", sector_id="s-governanca")
    tasks_app.users.put("gestora", property_id="p-1", sector_id="s-gerencia")
    tasks_app.users.put("gestor-ana", property_id="p-1", sector_id="s-diretoria")
    return tasks_app


def _create(app: TasksTestApp, author: str, assignee: str | None = None) -> str:
    body: dict[str, Any] = {"title": "Repor toalhas"}
    if assignee is not None:
        body["assigneeId"] = assignee
    headers = {**full_token(author), "Idempotency-Key": str(uuid.uuid4())}
    response = app.client.post(URL, json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["data"]["id"]


def _run(app: TasksTestApp) -> ReconciliationReport:
    use_case = ReconcileAssignees(
        PostgresUnitOfWork(app.session_factory), app.audit, app.users, app.managers
    )
    return use_case.run_pass("c-reconciliacao")


def _row(app: TasksTestApp, task_id: str) -> TaskModel:
    with app.session_factory() as session:
        row = session.get(TaskModel, uuid.UUID(task_id))
    assert row is not None
    return row


def _history(app: TasksTestApp, task_id: str) -> list[TaskHistoryModel]:
    with app.session_factory() as session:
        return list(
            session.execute(
                select(TaskHistoryModel)
                .where(TaskHistoryModel.task_id == uuid.UUID(task_id))
                .order_by(TaskHistoryModel.occurred_at, TaskHistoryModel.id)
            ).scalars()
        )


def _system_events(app: TasksTestApp) -> list[Any]:
    return [e for e in app.audit.list_events() if e.action is not AuditAction.TASK_CREATED]


# --- Inativacao (FR-017) ----------------------------------------------------------------


def test_inativacao_passa_ao_gestor_e_registra_no_historico(team: TasksTestApp) -> None:
    task_id = _create(team, "ana", "bruno")
    team.users.put("bruno", "inactive")
    team.managers.by_property["p-1"] = "gestora"

    report = _run(team)

    row = _row(team, task_id)
    assert row.assignee_id == "gestora"
    assert (row.assignee_property_id, row.assignee_sector_id) == ("p-1", "s-gerencia")
    assert report.reassigned == 1
    created, changed = _history(team, task_id)
    assert created.action == "created"
    assert changed.action == "assignee_changed_by_system"
    assert (changed.actor_type, changed.actor_id) == ("system", None)
    assert changed.reason == "assignee_inactivated"
    assert changed.changes == [{"field": "assigneeId", "from": "bruno", "to": "gestora"}]
    assert changed.correlation_id == "c-reconciliacao"
    [event] = _system_events(team)
    assert event.action is AuditAction.TASK_ASSIGNEE_CHANGED_BY_SYSTEM


def test_inativacao_sem_gestor_volta_a_quem_criou(team: TasksTestApp) -> None:
    task_id = _create(team, "ana", "bruno")
    team.users.put("bruno", "inactive")

    _run(team)

    row = _row(team, task_id)
    assert row.assignee_id == "ana"
    assert (row.assignee_property_id, row.assignee_sector_id) == ("p-1", "s-recepcao")


def test_lembrete_do_inativado_e_excluido_e_sai_do_get_task(team: TasksTestApp) -> None:
    task_id = _create(team, "bruno")
    team.users.put("bruno", "inactive")

    report = _run(team)

    row = _row(team, task_id)
    assert row.deleted_at is not None
    assert row.deletion_reason == "assignee_inactivated"
    assert report.deleted == 1
    # Sai de toda leitura, mas o historico fica (FR-017).
    team.users.put("bruno", property_id="p-1", sector_id="s-governanca")
    assert team.client.get(f"{URL}/{task_id}", headers=full_token("bruno")).status_code == 404
    actions = [item.action for item in _history(team, task_id)]
    assert actions == ["created", "deleted_by_system"]
    [deleted] = _history(team, task_id)[1:]
    assert deleted.reason == "assignee_inactivated"
    [event] = _system_events(team)
    assert event.action is AuditAction.REMINDER_DELETED_BY_SYSTEM


def test_quem_criou_tambem_inativo_passa_ao_gestor_de_quem_criou(team: TasksTestApp) -> None:
    # DEC-035: resolvido com a propriedade e o setor de quem criou guardados.
    task_id = _create(team, "ana", "bruno")
    team.users.put("bruno", "inactive")
    team.users.put("ana", "inactive")
    team.managers.by_sector[("p-1", "s-recepcao")] = "gestor-ana"

    _run(team)

    assert _row(team, task_id).assignee_id == "gestor-ana"
    assert ("p-1", "s-recepcao", "ana") in team.managers.calls


def test_quem_criou_inativo_e_sem_gestor_nao_muda_nada(team: TasksTestApp) -> None:
    task_id = _create(team, "ana", "bruno")
    team.users.put("bruno", "inactive")
    team.users.put("ana", "inactive")

    report = _run(team)

    assert _row(team, task_id).assignee_id == "bruno"
    assert report.without_active_owner == (task_id,)
    assert [item.action for item in _history(team, task_id)] == ["created"]
    assert _system_events(team) == []


# --- Transferencia (FR-018) -------------------------------------------------------------


def test_transferencia_devolve_a_tarefa_a_quem_criou(team: TasksTestApp) -> None:
    task_id = _create(team, "ana", "bruno")
    team.users.put("bruno", property_id="p-2", sector_id="s-1")

    _run(team)

    row = _row(team, task_id)
    assert row.assignee_id == "ana"
    [_, changed] = _history(team, task_id)
    assert changed.action == "assignee_changed_by_system"
    assert changed.reason == "assignee_transferred"
    assert changed.changes == [{"field": "assigneeId", "from": "bruno", "to": "ana"}]


def test_transferencia_mantem_o_lembrete_com_a_propriedade_nova(team: TasksTestApp) -> None:
    task_id = _create(team, "bruno")
    team.users.put("bruno", property_id="p-2", sector_id="s-1")

    report = _run(team)

    row = _row(team, task_id)
    assert (row.assignee_id, row.deleted_at) == ("bruno", None)
    assert (row.assignee_property_id, row.assignee_sector_id) == ("p-2", "s-1")
    assert report.links_updated == 1
    assert [item.action for item in _history(team, task_id)] == ["created"]
    assert _system_events(team) == []


def test_segunda_passagem_nao_muda_nada(team: TasksTestApp) -> None:
    first = _create(team, "ana", "bruno")
    second = _create(team, "bruno")
    team.users.put("bruno", "inactive")
    team.managers.by_property["p-1"] = "gestora"
    _run(team)
    events = len(team.audit.list_events())

    report = _run(team)

    assert (report.reassigned, report.deleted, report.links_updated) == (0, 0, 0)
    assert len(team.audit.list_events()) == events
    assert len(_history(team, first)) == 2
    assert len(_history(team, second)) == 2


# --- Tarefa devolvida (SPEC-036, T055; ADR-046, D13 e D19) ----------------------------------


def _store_returned(app: TasksTestApp) -> str:
    return store_one(
        app,
        created_by_property_id="p-1",
        created_by_sector_id="s-recepcao",
        **RETURNED_BY_BRUNO,
    ).id


def test_devolvida_de_quem_foi_inativado_passa_ao_gestor_dele(team: TasksTestApp) -> None:
    task_id = _store_returned(team)
    # Uma tarefa atribuida na mesma passagem: a devolvida nao a interrompe.
    assigned = _create(team, "gestora", "bruno")
    team.users.put("ana", "inactive")
    team.managers.by_sector[("p-1", "s-recepcao")] = "gestor-ana"

    report = _run(team)

    row = _row(team, task_id)
    assert (row.assignee_id, row.assignee_sector_id, row.version) == (
        "gestor-ana",
        "s-diretoria",
        2,
    )
    assert (row.returned_by, row.returned_at, row.return_reason) == (None, None, None)
    assert (report.checked_tasks, report.reassigned) == (2, 1)
    assert _row(team, assigned).assignee_id == "bruno"
    [changed] = _history(team, task_id)
    assert (changed.action, changed.reason) == (
        "assignee_changed_by_system",
        "creator_inactivated",
    )
    assert changed.changes == [{"field": "assigneeId", "from": None, "to": "gestor-ana"}]
    # O gestor passa a ve-la.
    response = team.client.get(f"{URL}/{task_id}", headers=full_token("gestor-ana"))
    assert response.status_code == 200
    assert response.json()["data"]["returned"] is False


def test_devolvida_de_quem_foi_inativado_sem_gestor_nao_muda(team: TasksTestApp) -> None:
    task_id = _store_returned(team)
    before = read(team, task_id)
    team.users.put("ana", "inactive")

    report = _run(team)

    assert read(team, task_id) == before
    assert report.without_active_owner == (task_id,)
    assert _history(team, task_id) == [] and _system_events(team) == []


def test_devolvida_de_quem_foi_transferido_guarda_o_vinculo_novo(team: TasksTestApp) -> None:
    task_id = _store_returned(team)
    team.users.put("ana", property_id="p-2", sector_id="s-1")

    _run(team)

    row = _row(team, task_id)
    assert (row.created_by_property_id, row.created_by_sector_id) == ("p-2", "s-1")
    assert (row.assignee_id, row.returned_by, row.version) == (None, "bruno", 1)
    assert _history(team, task_id) == [] and _system_events(team) == []
    # Inativado depois, vale o gestor da propriedade nova.
    team.users.put("ana", "inactive")
    team.managers.by_property["p-2"] = "gestora"
    _run(team)
    assert _row(team, task_id).assignee_id == "gestora"
