"""Contrato de `listMyTasks` (`GET /api/v1/tasks`; SPEC-036, T024 e T077).

Cenarios 1.1, 1.3, 1.4, 1.5, 1.6 e 1.8 da historia de usuario 1. Rodam com
`TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from datetime import date, time, timedelta
from typing import Any

import pytest
from contract_schema import assert_matches
from stored_tasks import NOW, RETURNED_BY_BRUNO, freeze_clock, store_one
from tasks_app import TasksTestApp, full_token, token
from tasks_database import requires_postgres

from tasks_api.domain.permissions import TASKS_CREATE, TASKS_READ, TASKS_UPDATE
from tasks_api.domain.task import TaskStatus

pytestmark = requires_postgres

URL = "/api/v1/tasks"
TODAY = date(2026, 12, 8)
BOXES = ("reminders", "received", "sent")


@pytest.fixture(autouse=True)
def _clock_and_people(tasks_app: TasksTestApp) -> None:
    freeze_clock(tasks_app)
    for user_id in ("ana", "bruno", "carla"):
        tasks_app.users.put(user_id, name=user_id.title(), photo_file_id=f"foto-{user_id}")


def _list(tasks_app: TasksTestApp, user_id: str, **params: Any) -> dict[str, Any]:
    response = tasks_app.client.get(URL, params=params, headers=full_token(user_id))
    assert response.status_code == 200, response.text
    assert_matches(response.json(), "TaskListPage")
    return response.json()["data"]


def _ids(data: dict[str, Any]) -> list[str]:
    return [item["id"] for item in data["items"]]


def test_cenario_1_1_cada_bloco_traz_so_os_seus_itens(tasks_app: TasksTestApp) -> None:
    reminder = store_one(tasks_app, assignee_id="ana")
    sent = store_one(tasks_app)
    returned = store_one(tasks_app, created_at=NOW + timedelta(minutes=1), **RETURNED_BY_BRUNO)
    received = store_one(tasks_app, created_by="carla", assignee_id="ana")

    found = {box: _ids(_list(tasks_app, "ana", box=box)) for box in BOXES}

    assert found == {
        "reminders": [reminder.id],
        "received": [received.id],
        "sent": [sent.id, returned.id],
    }


def test_cenario_1_3_atrasado_no_grupo_e_com_o_sinal(tasks_app: TasksTestApp) -> None:
    yesterday = store_one(tasks_app, due_date=TODAY - timedelta(days=1))
    earlier = store_one(tasks_app, due_date=TODAY, due_time=time(11, 59))
    later = store_one(tasks_app, due_date=TODAY, due_time=time(12, 0))

    data = _list(tasks_app, "bruno", box="received")

    assert [(i["id"], i["dueGroup"], i["overdue"]) for i in data["items"]] == [
        (yesterday.id, "overdue", True),
        (earlier.id, "overdue", True),
        (later.id, "today", False),
    ]
    assert data["items"][1]["dueDate"] == "2026-12-08"
    assert data["items"][1]["dueTime"] == "11:59"
    assert data["counts"] == {
        "overdue": 2,
        "today": 1,
        "upcoming": 0,
        "noDueDate": 0,
        "completed": 0,
    }
    assert data["pagination"] == {"page": 1, "pageSize": 50, "totalItems": 3, "totalPages": 1}


def test_cenario_1_4_a_pessoa_de_cada_bloco_sem_foto(tasks_app: TasksTestApp) -> None:
    store_one(tasks_app)
    store_one(tasks_app, assignee_id="ana")

    [received] = _list(tasks_app, "bruno", box="received")["items"]
    [sent] = _list(tasks_app, "ana", box="sent")["items"]
    [reminder] = _list(tasks_app, "ana", box="reminders")["items"]

    assert received["createdBy"] == {"id": "ana", "name": "Ana"}
    assert sent["assignee"] == {"id": "bruno", "name": "Bruno"}
    people = {"createdBy", "assignee", "returnedBy"}
    assert people & set(received) == {"createdBy"}
    assert people & set(sent) == {"assignee"}
    assert people & set(reminder) == set()
    assert reminder["reminder"] is True
    # O item nao mostra foto: nenhuma chamada a Arquivos (D17).
    assert tasks_app.photos.calls == []


def test_devolvida_traz_quem_devolveu_aberta_e_concluida(tasks_app: TasksTestApp) -> None:
    store_one(tasks_app, **RETURNED_BY_BRUNO)
    store_one(
        tasks_app,
        status=TaskStatus.DONE,
        completed_at=NOW - timedelta(days=1),
        **RETURNED_BY_BRUNO,
    )

    for section in ("open", "completed"):
        [item] = _list(tasks_app, "ana", box="sent", section=section)["items"]
        assert item["returned"] is True
        assert item["returnedBy"] == {"id": "bruno", "name": "Bruno"}
        assert "assignee" not in item
    # Quem devolveu deixa de ver a tarefa.
    assert _ids(_list(tasks_app, "bruno", box="received")) == []


def test_cenario_1_4_sem_usuarios_a_lista_sai_sem_a_pessoa(tasks_app: TasksTestApp) -> None:
    store_one(tasks_app)
    store_one(tasks_app, **RETURNED_BY_BRUNO)
    tasks_app.users.down = True

    [received] = _list(tasks_app, "bruno", box="received")["items"]
    sent = _list(tasks_app, "ana", box="sent")["items"]

    assert "createdBy" not in received
    assert len(sent) == 2
    assert all("assignee" not in item and "returnedBy" not in item for item in sent)


def test_cenarios_1_5_e_1_6_concluidas_dos_ultimos_30_dias(tasks_app: TasksTestApp) -> None:
    def done(days: int) -> str:
        return store_one(
            tasks_app, status=TaskStatus.DONE, completed_at=NOW - timedelta(days=days)
        ).id

    old, month, recent = done(31), done(29), done(1)

    completed = _list(tasks_app, "bruno", box="received", section="completed")
    opened = _list(tasks_app, "bruno", box="received")

    assert _ids(completed) == [recent, month]
    assert completed["items"][0]["completedAt"] == "2026-12-07T15:00:00Z"
    assert all("dueGroup" not in item for item in completed["items"])
    assert completed["counts"]["completed"] == opened["counts"]["completed"] == 2
    assert _ids(opened) == []
    # A de 31 dias sai da lista, mas continua existindo.
    detail = tasks_app.client.get(f"{URL}/{old}", headers=full_token("bruno"))
    assert detail.status_code == 200


def test_cenario_1_8_terceiro_nao_ve_em_nenhum_bloco(tasks_app: TasksTestApp) -> None:
    store_one(tasks_app)
    store_one(tasks_app, status=TaskStatus.DONE, completed_at=NOW)
    store_one(tasks_app, **RETURNED_BY_BRUNO)

    for box in BOXES:
        for section in ("open", "completed"):
            data = _list(tasks_app, "carla", box=box, section=section)
            assert data["items"] == []
            assert set(data["counts"].values()) == {0}
            assert data["pagination"]["totalPages"] == 0


@pytest.mark.parametrize(
    ("params", "field", "reason"),
    [
        ({}, "box", "required"),
        ({"box": "outro"}, "box", "invalid_format"),
        ({"box": "sent", "section": "todas"}, "section", "invalid_format"),
        ({"box": "sent", "page": 0}, "page", "invalid_format"),
        ({"box": "sent", "pageSize": 101}, "pageSize", "invalid_format"),
        ({"box": "sent", "search": "toalhas"}, "search", None),
    ],
)
def test_parametro_invalido_da_400(
    tasks_app: TasksTestApp, params: dict[str, Any], field: str, reason: str | None
) -> None:
    response = tasks_app.client.get(URL, params=params, headers=full_token("ana"))

    assert response.status_code == 400
    assert_matches(response.json(), "Error")
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"] == {"field": field} | ({"reason": reason} if reason else {})


def test_sem_permissao_de_ler_da_403(tasks_app: TasksTestApp) -> None:
    response = tasks_app.client.get(
        URL, params={"box": "sent"}, headers=token("ana", TASKS_CREATE, TASKS_UPDATE)
    )

    assert response.status_code == 403
    assert_matches(response.json(), "Error")
    assert response.json()["error"]["details"] == {"requiredPermission": TASKS_READ}
