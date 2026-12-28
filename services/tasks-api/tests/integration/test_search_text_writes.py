"""O texto buscavel acompanha a tarefa na gravacao (SPEC-039, T005; D2).

Criada e editada pela API: o texto entra na mesma transacao, a edicao do titulo ou da
descricao o troca, e nada disso soma `version` alem da propria edicao. Rodam com
`TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid

from sqlalchemy import text
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

pytestmark = requires_postgres


def _stored(tasks_app: TasksTestApp, task_id: str) -> tuple[str | None, int]:
    with tasks_app.session_factory() as session:
        row = session.execute(
            text("SELECT search_text, version FROM tasks WHERE id = :id"), {"id": task_id}
        ).one()
    return row.search_text, row.version


def _create(tasks_app: TasksTestApp, **body: object) -> dict[str, object]:
    response = tasks_app.client.post(
        "/api/v1/tasks",
        json=body,
        headers={**full_token("ana"), "Idempotency-Key": str(uuid.uuid4())},
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


def test_a_tarefa_criada_ja_tem_o_texto_normalizado(tasks_app: TasksTestApp) -> None:
    task = _create(tasks_app, title="Trocar LÂMPADA", description="Quarto 204, ala B")

    assert _stored(tasks_app, str(task["id"])) == ("trocar lampada quarto 204 ala b", 1)


def test_a_edicao_troca_o_texto_sem_somar_version_alem_da_edicao(
    tasks_app: TasksTestApp,
) -> None:
    task = _create(tasks_app, title="Repor toalhas")

    response = tasks_app.client.patch(
        f"/api/v1/tasks/{task['id']}",
        json={"title": "Repor lençóis", "description": "Andar 3"},
        headers={**full_token("ana"), "If-Match": '"v1"'},
    )
    assert response.status_code == 200, response.text

    assert _stored(tasks_app, str(task["id"])) == ("repor lencois andar 3", 2)


def test_limpar_a_descricao_tira_as_palavras_dela(tasks_app: TasksTestApp) -> None:
    task = _create(tasks_app, title="Repor toalhas", description="Andar 3")

    response = tasks_app.client.patch(
        f"/api/v1/tasks/{task['id']}",
        json={"description": None},
        headers={**full_token("ana"), "If-Match": '"v1"'},
    )
    assert response.status_code == 200, response.text

    assert _stored(tasks_app, str(task["id"]))[0] == "repor toalhas"


def test_mudar_o_status_mantem_o_texto(tasks_app: TasksTestApp) -> None:
    task = _create(tasks_app, title="Repor toalhas")

    response = tasks_app.client.put(
        f"/api/v1/tasks/{task['id']}/status",
        json={"status": "done"},
        headers={**full_token("ana"), "If-Match": '"v1"'},
    )
    assert response.status_code == 200, response.text

    assert _stored(tasks_app, str(task["id"])) == ("repor toalhas", 2)
