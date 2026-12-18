"""Contrato de `listSearchAssignees` (`GET /api/v1/tasks/search/assignees`; SPEC-039, T024).

Cenario 3.2: so quem e responsavel de tarefa que a pessoa ve, pelo nome, e o `assigneeId`
escolhido filtra a busca. A resposta segue `AssigneeOptionPage`. Rodam com
`TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from typing import Any

import pytest
from contract_schema import (
    assert_error_example,
    assert_matches,
    assert_validation_error,
)
from stored_tasks import RETURNED_BY_BRUNO, freeze_clock, store_one
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

pytestmark = requires_postgres

URL = "/api/v1/tasks/search/assignees"


@pytest.fixture(autouse=True)
def _clock_and_people(tasks_app: TasksTestApp) -> None:
    freeze_clock(tasks_app)
    tasks_app.users.put("ana", name="Ana Souza", photo_file_id="foto-ana")
    tasks_app.users.put("bruno", name="Bruno Lima")
    tasks_app.users.put(
        "carla", name="Carla Mendes", photo_file_id="foto-carla", job_title_id="cargo-gov"
    )
    tasks_app.users.put("diego", name="Diego Alves", status="inactive")
    tasks_app.users.put("elisa", name="Élida Ramos")


def _list(tasks_app: TasksTestApp, **params: Any) -> dict[str, Any]:
    response = tasks_app.client.get(URL, params=params, headers=full_token("ana"))
    assert response.status_code == 200, response.text
    assert_matches(response.json(), "AssigneeOptionPage")
    return response.json()["data"]


def test_cenario_3_2_so_responsaveis_do_que_a_pessoa_ve_ordenados_pelo_nome(
    tasks_app: TasksTestApp,
) -> None:
    store_one(tasks_app, assignee_id="carla")
    store_one(tasks_app)
    store_one(tasks_app, assignee_id="diego")
    store_one(tasks_app, **RETURNED_BY_BRUNO)
    # Entre outras duas pessoas: a responsavel dela nao entra.
    store_one(tasks_app, created_by="bruno", assignee_id="elisa")

    data = _list(tasks_app)

    assert [item["name"] for item in data["items"]] == ["Bruno Lima", "Carla Mendes", "Diego Alves"]
    assert data["items"][1]["photoUrl"] == "https://arquivos.local/foto-carla?assinatura=x"
    assert data["items"][1]["jobTitleName"] == "Cargo cargo-gov"
    assert "jobTitleName" not in data["items"][0]
    assert data["pagination"] == {"page": 1, "pageSize": 50, "totalItems": 3, "totalPages": 1}


def test_cenario_3_2_trecho_do_nome_sem_acento(tasks_app: TasksTestApp) -> None:
    store_one(tasks_app, created_by="ana", assignee_id="elisa")
    store_one(tasks_app, assignee_id="carla")

    assert [i["id"] for i in _list(tasks_app, search="ELIDA")["items"]] == ["elisa"]
    assert [i["id"] for i in _list(tasks_app, search="mend")["items"]] == ["carla"]


def test_cenario_3_2_a_pessoa_escolhida_filtra_a_busca(tasks_app: TasksTestApp) -> None:
    to_carla = store_one(tasks_app, assignee_id="carla")
    store_one(tasks_app)

    (chosen,) = _list(tasks_app, search="carla")["items"]
    response = tasks_app.client.get(
        "/api/v1/tasks/search", params={"assigneeId": chosen["id"]}, headers=full_token("ana")
    )

    assert [item["id"] for item in response.json()["data"]["items"]] == [to_carla.id]


@pytest.mark.parametrize(
    "params",
    [{"search": "a"}, {"search": "x" * 101}, {"scope": "todos"}, {"page": 0}, {"nome": "ana"}],
)
def test_parametro_invalido_400(tasks_app: TasksTestApp, params: dict[str, Any]) -> None:
    response = tasks_app.client.get(URL, params=params, headers=full_token("ana"))

    assert_validation_error(response)


def test_usuarios_fora_do_ar_503(tasks_app: TasksTestApp) -> None:
    store_one(tasks_app)
    tasks_app.users.down = True

    response = tasks_app.client.get(URL, headers=full_token("ana"))

    assert_error_example(response, 503, "ServiceUnavailable")
