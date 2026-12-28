"""Quem ve o que na busca, contra o PostgreSQL: historia 2 da SPEC-039 (T016).

Cenarios 2.1, 2.2, 2.4 (parte `mine`), 2.6 e 2.7, a devolvida e o SC-002: tudo o que a
busca devolve, `getTask` abre para a mesma pessoa. A parte `team` (2.3, 2.4 e o 503) esta em
`test_search_team_scope.py` (T017). Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy import text
from stored_tasks import NOW, RETURNED_BY_BRUNO, freeze_clock, store_one
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

from tasks_api.domain.task import TaskStatus

pytestmark = requires_postgres

URL = "/api/v1/tasks/search"
PEOPLE = ("ana", "bruno", "carla", "gestor")


@pytest.fixture(autouse=True)
def _clock_and_people(tasks_app: TasksTestApp) -> None:
    freeze_clock(tasks_app)
    for user_id in PEOPLE:
        tasks_app.users.put(user_id, name=user_id.title())


def found(tasks_app: TasksTestApp, user_id: str, **params: Any) -> set[str]:
    response = tasks_app.client.get(URL, params=params, headers=full_token(user_id))
    assert response.status_code == 200, response.text
    return {item["id"] for item in response.json()["data"]["items"]}


def test_cenario_2_1_terceiro_nao_encontra_tarefa_entre_outras_duas_pessoas(
    tasks_app: TasksTestApp,
) -> None:
    task = store_one(tasks_app, title="Conferir enxoval")

    assert found(tasks_app, "ana", q="enxoval") == {task.id}
    assert found(tasks_app, "bruno", q="enxoval") == {task.id}
    assert found(tasks_app, "carla", q="enxoval") == set()


def test_cenario_2_2_lembrete_alheio_nao_aparece_nem_para_o_gestor(
    tasks_app: TasksTestApp,
) -> None:
    reminder = store_one(tasks_app, title="Ligar para o médico", assignee_id="ana")

    assert found(tasks_app, "ana", q="medico") == {reminder.id}
    for user_id in ("bruno", "gestor"):
        assert found(tasks_app, user_id, q="medico") == set()


def test_cenario_2_4_mine_traz_os_lembretes_e_o_que_a_pessoa_criou_ou_recebeu(
    tasks_app: TasksTestApp,
) -> None:
    reminder = store_one(tasks_app, title="Vistoria lembrete", assignee_id="gestor", created_by="gestor")
    sent = store_one(tasks_app, title="Vistoria enviada", created_by="gestor", assignee_id="ana")
    received = store_one(tasks_app, title="Vistoria recebida", created_by="bruno", assignee_id="gestor")
    store_one(tasks_app, title="Vistoria da equipe", created_by="ana", assignee_id="bruno")

    assert found(tasks_app, "gestor", q="vistoria", scope="mine") == {
        reminder.id,
        sent.id,
        received.id,
    }


def test_cenario_2_6_quem_deixou_de_ver_nao_encontra_mais(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app, title="Repor frigobar")
    assert found(tasks_app, "bruno", q="frigobar") == {task.id}
    # A troca do responsavel confere a propriedade de quem cria e do colega (SPEC-035, D5).
    for user_id in ("ana", "carla"):
        tasks_app.users.put(user_id, property_id="hotel-1", name=user_id.title())

    response = tasks_app.client.patch(
        f"/api/v1/tasks/{task.id}",
        json={"assigneeId": "carla"},
        headers={**full_token("ana"), "If-Match": '"v1"'},
    )
    assert response.status_code == 200, response.text

    assert found(tasks_app, "bruno", q="frigobar") == set()
    assert found(tasks_app, "carla", q="frigobar") == {task.id}


def test_devolvida_aparece_para_quem_criou_e_nao_para_quem_devolveu(
    tasks_app: TasksTestApp,
) -> None:
    returned = store_one(tasks_app, title="Conferir minibar", **RETURNED_BY_BRUNO)

    assert found(tasks_app, "ana", q="minibar") == {returned.id}
    assert found(tasks_app, "bruno", q="minibar") == set()


def test_cenario_2_7_lembrete_excluido_e_tarefa_expurgada_nao_aparecem(
    tasks_app: TasksTestApp,
) -> None:
    store_one(
        tasks_app,
        title="Lembrete excluído",
        assignee_id="ana",
        deleted_at=NOW,
        deletion_reason="deleted_by_creator",
    )
    purged = store_one(
        tasks_app,
        title="Lembrete antigo",
        assignee_id="ana",
        status=TaskStatus.DONE,
        completed_at=NOW - timedelta(days=6 * 365),
    )
    with tasks_app.session_factory.begin() as session:
        # O que a rotina de guarda faz: a linha sai do banco (ADR-046).
        session.execute(text("DELETE FROM tasks WHERE id = :id"), {"id": purged.id})

    assert found(tasks_app, "ana", q="lembrete") == set()


def test_sc_002_tudo_o_que_a_busca_devolve_get_task_abre(tasks_app: TasksTestApp) -> None:
    owners = [("ana", "ana"), ("ana", "bruno"), ("bruno", "ana"), ("bruno", "carla")]
    for index, (created_by, assignee) in enumerate(owners):
        store_one(tasks_app, title=f"Auditoria {index}", created_by=created_by, assignee_id=assignee)
    store_one(tasks_app, title="Auditoria devolvida", **RETURNED_BY_BRUNO)

    for user_id in PEOPLE:
        results = found(tasks_app, user_id, status=["todo", "inProgress", "done", "returned"])
        for task_id in results:
            response = tasks_app.client.get(f"/api/v1/tasks/{task_id}", headers=full_token(user_id))
            assert response.status_code == 200, (user_id, task_id)
        # E nada que `getTask` abriria fica de fora.
        with tasks_app.session_factory() as session:
            all_ids = [str(row) for row in session.execute(text("SELECT id FROM tasks")).scalars()]
        opened = {
            task_id
            for task_id in all_ids
            if tasks_app.client.get(
                f"/api/v1/tasks/{task_id}", headers=full_token(user_id)
            ).status_code
            == 200
        }
        assert results == opened, user_id


def test_identificador_inventado_nao_amplia_o_alcance(tasks_app: TasksTestApp) -> None:
    store_one(tasks_app, title="Conferir enxoval")

    assert found(tasks_app, "carla", q="enxoval", assigneeId="bruno") == set()
    assert found(tasks_app, "carla", assigneeId=str(uuid.uuid4())) == set()
