"""Edicao e troca do responsavel no PostgreSQL (SPEC-036, T045; D6, D12 e SC-004).

Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta
from typing import Any

import pytest
from stored_tasks import NOW, freeze_clock, history_of, read, store_one
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

from tasks_api.domain.audit import AuditAction
from tasks_api.domain.task import Task
from tasks_api.infrastructure.postgres_history_repository import (
    PostgresHistoryRepository,
)

pytestmark = requires_postgres

URL = "/api/v1/tasks"


@pytest.fixture(autouse=True)
def _clock_and_people(tasks_app: TasksTestApp) -> None:
    freeze_clock(tasks_app)
    tasks_app.users.put("ana", property_id="p-1", sector_id="s-recepcao")
    tasks_app.users.put("bruno", property_id="p-1", sector_id="s-governanca")
    tasks_app.users.put("carla", property_id="p-1", sector_id="s-cozinha")


def _store(tasks_app: TasksTestApp, **changes: Any) -> Task:
    """Tarefa de "ana" para "bruno", com os vinculos guardados antes de "ana" mudar de
    setor."""

    links = {
        "assignee_property_id": "p-1",
        "assignee_sector_id": "s-governanca",
        "created_by_property_id": "p-1",
        "created_by_sector_id": "s-antigo",
    }
    return store_one(tasks_app, **{**links, **changes})


def _update(tasks_app: TasksTestApp, task_id: str, body: dict[str, Any], version: int = 1) -> None:
    response = tasks_app.client.patch(
        f"{URL}/{task_id}",
        json=body,
        headers={**full_token("ana"), "If-Match": f'"v{version}"'},
    )
    assert response.status_code == 200, response.text


def _sees(tasks_app: TasksTestApp, user_id: str, task_id: str) -> tuple[int, bool]:
    """O codigo de `getTask` e se a tarefa esta em Recebidas."""

    headers = full_token(user_id)
    detail = tasks_app.client.get(f"{URL}/{task_id}", headers=headers)
    received = tasks_app.client.get(URL, params={"box": "received"}, headers=headers)
    ids = [item["id"] for item in received.json()["data"]["items"]]
    return detail.status_code, task_id in ids


def test_cenario_3_2_um_item_por_pedido_com_o_anterior_e_o_novo(tasks_app: TasksTestApp) -> None:
    task = _store(tasks_app)

    _update(
        tasks_app,
        task.id,
        {"title": "Repor lençóis", "dueDate": "2026-12-10", "dueTime": "14:30"},
    )
    # O historico sai pela hora de cada alteracao.
    freeze_clock(tasks_app, NOW + timedelta(hours=1))
    _update(tasks_app, task.id, {"dueDate": None, "assigneeId": "carla"}, version=2)

    first, second = history_of(tasks_app, task.id)
    assert (first.action, first.actor_id, first.occurred_at) == ("updated", "ana", NOW)
    assert list(first.changes) == [
        {"field": "title", "from": "Repor toalhas", "to": "Repor lençóis"},
        {"field": "dueDate", "from": None, "to": "2026-12-10"},
        {"field": "dueTime", "from": None, "to": "14:30"},
    ]
    assert list(second.changes) == [
        {"field": "assigneeId", "from": "bruno", "to": "carla"},
        {"field": "dueDate", "from": "2026-12-10", "to": None},
        {"field": "dueTime", "from": "14:30", "to": None},
    ]
    assert read(tasks_app, task.id).version == 3
    events = tasks_app.audit.list_events()
    assert [(e.action, e.resource_id, e.metadata) for e in events] == [
        (AuditAction.TASK_UPDATED, task.id, {})
    ] * 2


def test_cenario_3_4_a_troca_muda_quem_ve_e_os_vinculos_guardados(
    tasks_app: TasksTestApp,
) -> None:
    task = _store(tasks_app)
    assert _sees(tasks_app, "bruno", task.id) == (200, True)

    _update(tasks_app, task.id, {"assigneeId": "carla"})

    assert _sees(tasks_app, "bruno", task.id) == (404, False)
    assert _sees(tasks_app, "carla", task.id) == (200, True)
    assert read(tasks_app, task.id) == replace(
        task,
        assignee_id="carla",
        assignee_sector_id="s-cozinha",
        created_by_sector_id="s-recepcao",
        version=2,
    )


def test_cenario_3_6_a_si_mesmo_deixa_o_vinculo_do_responsavel_nulo(
    tasks_app: TasksTestApp,
) -> None:
    task = _store(tasks_app)

    _update(tasks_app, task.id, {"assigneeId": "ana"})

    assert _sees(tasks_app, "bruno", task.id) == (404, False)
    stored = read(tasks_app, task.id)
    assert stored.reminder is True
    assert (stored.assignee_property_id, stored.assignee_sector_id) == (None, None)


def test_falha_no_historico_desfaz_a_edicao(
    tasks_app: TasksTestApp, monkeypatch: pytest.MonkeyPatch
) -> None:
    task = _store(tasks_app)

    def broken_add(self: PostgresHistoryRepository, entry: object) -> None:
        raise RuntimeError("falha simulada no historico")

    monkeypatch.setattr(PostgresHistoryRepository, "add", broken_add)

    with pytest.raises(RuntimeError):
        _update(tasks_app, task.id, {"title": "Outro"})

    assert read(tasks_app, task.id) == task
    assert tasks_app.audit.list_events() == []
