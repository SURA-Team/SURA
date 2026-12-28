"""Contrato de `getTask` com as pessoas da tarefa (SPEC-036, T043 e T080; D10 e D23).

Cenario 3.1 da historia de usuario 3 e o caso "Pessoas (D10)". Rodam com
`TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from typing import Any

import pytest
from contract_schema import assert_matches
from stored_tasks import RETURNED_BY_BRUNO, freeze_clock, store_one
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

from tasks_api.domain.task import SourceType, TaskSource

pytestmark = requires_postgres

ANA = {
    "id": "ana",
    "name": "Ana Souza",
    "jobTitleName": "Cargo c-gerente",
    "photoUrl": "https://arquivos.local/f-ana?assinatura=x",
}
# Sem cargo e sem foto: os campos ficam ausentes.
BRUNO = {"id": "bruno", "name": "Bruno Lima"}


@pytest.fixture(autouse=True)
def _clock_and_people(tasks_app: TasksTestApp) -> None:
    freeze_clock(tasks_app)
    tasks_app.users.put(
        "ana", name="Ana Souza", photo_file_id="f-ana", job_title_id="c-gerente"
    )
    tasks_app.users.put("bruno", name="Bruno Lima")


def _get(tasks_app: TasksTestApp, task_id: str, user_id: str) -> dict[str, Any]:
    response = tasks_app.client.get(f"/api/v1/tasks/{task_id}", headers=full_token(user_id))
    assert response.status_code == 200, response.text
    assert_matches(response.json(), "TaskEnvelope")
    data = response.json()["data"]
    assert response.headers["ETag"] == f'"v{data["version"]}"'
    return data


@pytest.mark.parametrize("viewer", ["ana", "bruno"])
def test_cenario_3_1_detalhe_com_as_pessoas_e_a_origem(
    tasks_app: TasksTestApp, viewer: str
) -> None:
    task = store_one(
        tasks_app,
        description="Andar 3",
        source=TaskSource(SourceType.CHAT_MESSAGE, "conv-1", "msg-1"),
        version=3,
    )

    data = _get(tasks_app, task.id, viewer)

    assert (data["createdBy"], data["assignee"]) == (ANA, BRUNO)
    assert data["version"] == 3
    assert data["description"] == "Andar 3"
    assert data["source"] == {
        "type": "chatMessage",
        "conversationId": "conv-1",
        "messageId": "msg-1",
    }
    # Uma consulta a Usuarios, e a foto com o access token de quem pede.
    assert tasks_app.users.lookups == [["ana", "bruno"]]
    access_token = full_token(viewer)["Authorization"].removeprefix("Bearer ")
    assert tasks_app.photos.calls == [("f-ana", access_token)]


def test_lembrete_traz_a_mesma_pessoa_nos_dois_papeis(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app, assignee_id="ana")

    data = _get(tasks_app, task.id, "ana")

    assert data["createdBy"] == data["assignee"] == ANA
    assert tasks_app.users.lookups == [["ana"]]


def test_devolvida_traz_quem_devolveu(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app, **RETURNED_BY_BRUNO)

    data = _get(tasks_app, task.id, "ana")

    assert data["returnInfo"]["returnedBy"] == BRUNO
    assert data["createdBy"] == ANA
    assert "assignee" not in data


def test_quem_criou_ja_inativado_aparece_com_o_nome(tasks_app: TasksTestApp) -> None:
    tasks_app.users.put("ana", "inactive", name="Ana Souza")
    task = store_one(tasks_app)

    assert _get(tasks_app, task.id, "bruno")["createdBy"] == {"id": "ana", "name": "Ana Souza"}


def test_usuarios_indisponivel_devolve_a_tarefa_sem_as_pessoas(tasks_app: TasksTestApp) -> None:
    tasks_app.users.down = True
    task = store_one(tasks_app)
    returned = store_one(tasks_app, **RETURNED_BY_BRUNO)

    data = _get(tasks_app, task.id, "ana")

    assert "createdBy" not in data and "assignee" not in data
    assert (data["createdById"], data["assigneeId"]) == ("ana", "bruno")
    assert "returnedBy" not in _get(tasks_app, returned.id, "ana")["returnInfo"]


# Arquivos tira so a foto; Estrutura Organizacional, so o cargo.
@pytest.mark.parametrize(
    ("dependency", "missing"), [("photos", "photoUrl"), ("job_titles", "jobTitleName")]
)
def test_dependencia_indisponivel_tira_so_o_campo_dela(
    tasks_app: TasksTestApp, dependency: str, missing: str
) -> None:
    getattr(tasks_app, dependency).down = True
    task = store_one(tasks_app)

    data = _get(tasks_app, task.id, "bruno")

    assert data["createdBy"] == {k: v for k, v in ANA.items() if k != missing}


def test_quem_nao_ve_a_tarefa_nao_dispara_consulta(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)

    response = tasks_app.client.get(f"/api/v1/tasks/{task.id}", headers=full_token("carla"))

    assert response.status_code == 404
    assert tasks_app.users.lookups == []
