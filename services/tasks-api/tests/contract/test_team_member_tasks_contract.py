"""Contrato de `listTeamMemberTasks` (SPEC-038, T023).

A pagina segue `TaskListPage`, cada item traz `createdBy`, e as recusas seguem os exemplos
do contrato: 403 de quem nao e gestor, 404 de quem nao e da equipe e 400 do parametro
invalido. Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from typing import Any

import pytest
from contract_schema import assert_error_example, assert_matches
from stored_tasks import freeze_clock, store_one
from tasks_app import TasksTestApp, full_token, token
from tasks_database import requires_postgres
from team_support import MANAGER, member_tasks_url, set_up_team

from tasks_api.domain.permissions import TASKS_CREATE

pytestmark = requires_postgres


@pytest.fixture(autouse=True)
def _team(tasks_app: TasksTestApp) -> None:
    freeze_clock(tasks_app)
    set_up_team(tasks_app)


def _get(tasks_app: TasksTestApp, user_id: str = "ana", **params: Any) -> Any:
    return tasks_app.client.get(
        member_tasks_url(user_id), params=params, headers=full_token(MANAGER)
    )


@pytest.mark.parametrize("section", ["open", "completed"])
def test_pagina_segue_o_contrato(tasks_app: TasksTestApp, section: str) -> None:
    store_one(tasks_app, created_by="zeca", assignee_id="ana")

    response = _get(tasks_app, section=section)

    assert response.status_code == 200
    assert_matches(response.json(), "TaskListPage")


def test_cada_item_traz_quem_criou(tasks_app: TasksTestApp) -> None:
    store_one(tasks_app, created_by="zeca", assignee_id="ana")

    item = _get(tasks_app).json()["data"]["items"][0]

    # Como em Minhas tarefas, a lista traz o nome, sem foto nem cargo (`TaskPerson`).
    assert item["createdBy"] == {"id": "zeca", "name": "Zeca Rocha"}


def test_quem_nao_e_gestor_recebe_o_403_do_contrato(tasks_app: TasksTestApp) -> None:
    response = tasks_app.client.get(member_tasks_url("bia"), headers=full_token("ana"))

    assert_error_example(response, 403, "TeamForbidden")


def test_sem_permissao_de_leitura_e_403_forbidden(tasks_app: TasksTestApp) -> None:
    response = tasks_app.client.get(
        member_tasks_url("ana"), headers=token(MANAGER, TASKS_CREATE)
    )

    assert_error_example(response, 403, "Forbidden")


def test_pessoa_fora_da_equipe_e_404(tasks_app: TasksTestApp) -> None:
    assert_error_example(_get(tasks_app, "zeca"), 404, "TaskNotFound")


def test_dependencia_fora_e_503(tasks_app: TasksTestApp) -> None:
    tasks_app.managed_units.down = True

    assert_error_example(_get(tasks_app), 503, "ServiceUnavailable")


@pytest.mark.parametrize(
    ("params", "field", "reason"),
    [
        ({"section": "todas"}, "section", "invalid_format"),
        ({"page": 0}, "page", "invalid_format"),
        ({"pageSize": 101}, "pageSize", "invalid_format"),
        ({"box": "sent"}, "box", None),
    ],
)
def test_parametro_invalido_e_400(
    tasks_app: TasksTestApp, params: dict[str, Any], field: str, reason: str | None
) -> None:
    response = _get(tasks_app, **params)

    assert response.status_code == 400
    assert_matches(response.json(), "Error")
    assert response.json()["error"]["details"] == {"field": field} | (
        {"reason": reason} if reason else {}
    )


def test_identificador_longo_demais_e_400(tasks_app: TasksTestApp) -> None:
    response = _get(tasks_app, "u" * 65)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
