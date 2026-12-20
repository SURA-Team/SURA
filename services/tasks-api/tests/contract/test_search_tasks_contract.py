"""Contrato de `searchTasks` (`GET /api/v1/tasks/search`; SPEC-039, T008).

A resposta segue `TaskSearchPage`; cenario 1.1 (o item com o bloco e as pessoas) e 1.3 (uma
letra so e HTTP 400 no campo `q`), e as recusas de entrada e de acesso. Rodam com
`TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from datetime import date, time
from typing import Any

import pytest
from contract_schema import (
    assert_error_example,
    assert_matches,
    assert_validation_error,
)
from stored_tasks import NOW, RETURNED_BY_BRUNO, freeze_clock, store_one
from tasks_app import TasksTestApp, full_token, token
from tasks_database import requires_postgres

from tasks_api.domain.permissions import TASKS_CREATE, TASKS_UPDATE
from tasks_api.domain.task import TaskStatus

pytestmark = requires_postgres

URL = "/api/v1/tasks/search"


@pytest.fixture(autouse=True)
def _clock_and_people(tasks_app: TasksTestApp) -> None:
    freeze_clock(tasks_app)
    for user_id in ("ana", "bruno"):
        tasks_app.users.put(user_id, name=user_id.title(), photo_file_id=f"foto-{user_id}")


def _refused(tasks_app: TasksTestApp, params: Any) -> dict[str, Any]:
    response = tasks_app.client.get(URL, params=params, headers=full_token("ana"))
    return assert_validation_error(response)


def test_cenario_1_1_a_pagina_segue_o_contrato(tasks_app: TasksTestApp) -> None:
    store_one(tasks_app, title="Trocar lâmpada", due_date=date(2026, 12, 9), due_time=time(8, 0))
    store_one(tasks_app, title="Lâmpada do lembrete", assignee_id="ana")
    store_one(tasks_app, title="Lâmpada concluída", status=TaskStatus.DONE, completed_at=NOW)
    store_one(tasks_app, title="Lâmpada devolvida", **RETURNED_BY_BRUNO)

    response = tasks_app.client.get(URL, params={"q": "lampada"}, headers=full_token("ana"))

    assert response.status_code == 200, response.text
    assert_matches(response.json(), "TaskSearchPage")
    items = response.json()["data"]["items"]
    assert {item["box"] for item in items} == {"sent", "reminders"}
    returned = next(item for item in items if item["returned"])
    assert "assignee" not in returned
    done = next(item for item in items if item["status"] == "done")
    assert done["completedAt"] == "2026-12-08T15:00:00Z"


def test_cenario_1_3_uma_letra_so_e_recusada_no_campo_q(tasks_app: TasksTestApp) -> None:
    assert _refused(tasks_app, {"q": "a"}) == {"field": "q", "reason": "invalid_format"}


def test_cenario_3_6_sem_texto_e_sem_filtro_e_recusado(tasks_app: TasksTestApp) -> None:
    assert _refused(tasks_app, {}) == {"field": "q", "reason": "required"}
    # O alcance e a pagina nao sao filtros.
    assert _refused(tasks_app, {"scope": "mine", "page": 1}) == {
        "field": "q",
        "reason": "required",
    }


def test_cenario_3_6_so_filtro_sem_texto_e_aceito(tasks_app: TasksTestApp) -> None:
    store_one(tasks_app)

    response = tasks_app.client.get(URL, params={"status": "todo"}, headers=full_token("ana"))

    assert response.status_code == 200, response.text
    assert_matches(response.json(), "TaskSearchPage")


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({"q": "x" * 101}, "q"),
        ({"q": "abc", "scope": "todos"}, "scope"),
        ({"status": "aberta"}, "status"),
        ({"status": ["todo", "todo"]}, "status"),
        ({"status": ["todo", "inProgress", "done", "returned", "todo"]}, "status"),
        ({"due": "amanha"}, "due"),
        ({"dueFrom": "10/12/2026"}, "dueFrom"),
        ({"q": "abc", "page": 0}, "page"),
        ({"q": "abc", "pageSize": 101}, "pageSize"),
        ({"q": "abc", "assigneeId": "x" * 65}, "assigneeId"),
    ],
)
def test_parametro_fora_do_formato_e_recusado_sem_ecoar_o_valor(
    tasks_app: TasksTestApp, params: dict[str, Any], field: str
) -> None:
    details = _refused(tasks_app, params)

    assert details["field"] == field
    assert "x" * 65 not in str(details)


def test_parametro_desconhecido_ou_repetido_e_recusado(tasks_app: TasksTestApp) -> None:
    assert _refused(tasks_app, {"q": "abc", "texto": "abc"})["field"] == "texto"
    assert _refused(tasks_app, [("q", "abc"), ("q", "def")])["field"] == "q"


def test_sem_token_401(tasks_app: TasksTestApp) -> None:
    response = tasks_app.client.get(URL, params={"q": "abc"})

    assert_error_example(response, 401, "AccessTokenFailed")


def test_sem_permissao_de_leitura_403(tasks_app: TasksTestApp) -> None:
    response = tasks_app.client.get(
        URL, params={"q": "abc"}, headers=token("ana", TASKS_CREATE, TASKS_UPDATE)
    )

    assert response.status_code == 403
    assert_matches(response.json(), "Error")
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert response.json()["error"]["details"] == {"requiredPermission": "tasks.tasks.read"}


def test_auth_api_fora_do_ar_503(tasks_app: TasksTestApp) -> None:
    tasks_app.auth.down = True

    response = tasks_app.client.get(URL, params={"q": "abc"}, headers=full_token("ana"))

    assert_error_example(response, 503, "ServiceUnavailable")


def test_usuarios_fora_do_ar_a_busca_sai_sem_as_pessoas(tasks_app: TasksTestApp) -> None:
    store_one(tasks_app, title="Trocar lâmpada")
    tasks_app.users.down = True

    response = tasks_app.client.get(URL, params={"q": "lampada"}, headers=full_token("ana"))

    assert response.status_code == 200, response.text
    assert_matches(response.json(), "TaskSearchPage")
    (item,) = response.json()["data"]["items"]
    assert "createdBy" not in item and "assignee" not in item
