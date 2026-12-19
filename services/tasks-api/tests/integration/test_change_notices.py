"""Avisos do que muda na tarefa, ponta a ponta no PostgreSQL (SPEC-037, T014; historia 2).

Rodam com `TASKS_TEST_POSTGRES_URL`. As alteracoes passam pela API; o Servico de
Notificacoes e o `FakeNotificationPublisher` do app de teste. O aviso e publicado logo
depois do commit, na mesma requisicao (SC-002), e o pedido de envio e apagado quando aceito.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sura_common.notifications import NotificationEvent
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

from tasks_api.api.dependencies import build_immediate_notifications
from tasks_api.application.reconcile_assignees import ReconcileAssignees
from tasks_api.infrastructure.database.models import NotificationOutboxModel
from tasks_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

pytestmark = requires_postgres

URL = "/api/v1/tasks"


@pytest.fixture
def team(tasks_app: TasksTestApp) -> TasksTestApp:
    tasks_app.users.put("ana", property_id="p-1", sector_id="s-recepcao")
    tasks_app.users.put("bruno", property_id="p-1", sector_id="s-governanca")
    tasks_app.users.put("carla", property_id="p-1", sector_id="s-governanca")
    tasks_app.users.put("gestora", property_id="p-1", sector_id="s-gerencia")
    return tasks_app


def _create(app: TasksTestApp, author: str, **body: Any) -> str:
    headers = {**full_token(author), "Idempotency-Key": str(uuid.uuid4())}
    response = app.client.post(
        URL, json={"title": "Repor toalhas", **body}, headers=headers
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]["id"]


def _version(app: TasksTestApp, task_id: str, user: str) -> str:
    response = app.client.get(f"{URL}/{task_id}", headers=full_token(user))
    assert response.status_code == 200, response.text
    return response.headers["ETag"]


def _patch(app: TasksTestApp, task_id: str, user: str, **body: Any) -> int:
    headers = {**full_token(user), "If-Match": _version(app, task_id, user)}
    return app.client.patch(f"{URL}/{task_id}", json=body, headers=headers).status_code


def _status(app: TasksTestApp, task_id: str, user: str, status: str) -> int:
    headers = {**full_token(user), "If-Match": _version(app, task_id, user)}
    response = app.client.put(
        f"{URL}/{task_id}/status", json={"status": status}, headers=headers
    )
    return response.status_code


def _return(app: TasksTestApp, task_id: str, user: str, reason: str) -> int:
    headers = {**full_token(user), "If-Match": _version(app, task_id, user)}
    response = app.client.post(
        f"{URL}/{task_id}/return", json={"reason": reason}, headers=headers
    )
    return response.status_code


def _notices(app: TasksTestApp) -> list[tuple[str, str, str | None]]:
    return sorted(
        (event.type, event.recipients[0].user_id, event.actor_id)
        for event in app.notifications.published.values()
    )


def _outbox(app: TasksTestApp) -> list[NotificationOutboxModel]:
    with app.session_factory() as session:
        return list(session.scalars(select(NotificationOutboxModel)))


def _only(app: TasksTestApp, notification_type: str) -> NotificationEvent:
    [event] = app.notifications.of_type(notification_type)
    return event


# --- 2.1 Atribuicao ----------------------------------------------------------------------


def test_cenario_2_1_tarefa_criada_para_um_colega(team: TasksTestApp) -> None:
    task_id = _create(team, "ana", assigneeId="bruno")

    # Publicado logo depois da resposta (SC-002), e apagado do outbox.
    assert _notices(team) == [("tasks.taskAssigned", "bruno", "ana")]
    assert _outbox(team) == []
    event = _only(team, "tasks.taskAssigned")
    assert (event.item_id, event.event_key) == (
        task_id,
        f"{task_id}:tasks.taskAssigned:1",
    )
    assert event.params == {}
    assert event.group_key is None


def test_lembrete_nao_avisa_ninguem(team: TasksTestApp) -> None:
    _create(team, "ana")

    assert _notices(team) == []


def test_cenario_2_1_e_2_4_troca_de_responsavel(team: TasksTestApp) -> None:
    task_id = _create(team, "ana", assigneeId="bruno")
    team.notifications.published.clear()

    assert _patch(team, task_id, "ana", assigneeId="carla") == 200

    assert _notices(team) == [
        ("tasks.taskAssigned", "carla", "ana"),
        ("tasks.taskReassigned", "bruno", "ana"),
    ]
    # O antigo responsavel ja nao abre a tarefa.
    response = team.client.get(f"{URL}/{task_id}", headers=full_token("bruno"))
    assert response.status_code == 404


def test_cenario_2_1_reconciliacao_passa_ao_gestor_sem_autor(
    team: TasksTestApp,
) -> None:
    task_id = _create(team, "ana", assigneeId="bruno")
    team.notifications.published.clear()
    team.users.put("bruno", "inactive")
    team.managers.by_property["p-1"] = "gestora"
    notifications = build_immediate_notifications(
        team.session_factory, team.notifications, "test"
    )

    ReconcileAssignees(
        PostgresUnitOfWork(team.session_factory),
        team.audit,
        team.users,
        team.managers,
        notifications=notifications,
    ).run_pass("c-reconciliacao")

    assert _notices(team) == [("tasks.taskAssigned", "gestora", None)]
    assert _only(team, "tasks.taskAssigned").item_id == task_id
    assert _outbox(team) == []


def test_a_reconciliacao_publica_os_avisos_num_envio_so(team: TasksTestApp) -> None:
    for _ in range(3):
        _create(team, "ana", assigneeId="bruno")
    team.notifications.published.clear()
    team.notifications.calls = 0
    team.users.put("bruno", "inactive")
    team.managers.by_property["p-1"] = "gestora"

    report = ReconcileAssignees(
        PostgresUnitOfWork(team.session_factory),
        team.audit,
        team.users,
        team.managers,
        notifications=build_immediate_notifications(
            team.session_factory, team.notifications, "test"
        ),
    ).run_pass("c-reconciliacao")

    assert report.reassigned == 3
    assert len(team.notifications.of_type("tasks.taskAssigned")) == 3
    # Com o Servico de Notificacoes lento, a passagem espera uma vez, e nao por tarefa.
    assert team.notifications.calls == 1
    assert _outbox(team) == []


# --- 2.2, 2.3 e 2.5 ----------------------------------------------------------------------


def test_cenario_2_2_conclusao_avisa_quem_criou(team: TasksTestApp) -> None:
    task_id = _create(team, "ana", assigneeId="bruno")
    team.notifications.published.clear()

    assert _status(team, task_id, "bruno", "done") == 200

    assert _notices(team) == [("tasks.taskCompleted", "ana", "bruno")]


def test_cenario_2_3_devolucao_avisa_sem_o_motivo(team: TasksTestApp) -> None:
    task_id = _create(team, "ana", assigneeId="bruno")
    team.notifications.published.clear()

    assert _return(team, task_id, "bruno", "Estou de folga") == 204

    assert _notices(team) == [("tasks.taskReturned", "ana", "bruno")]
    payload = _only(team, "tasks.taskReturned").to_payload()
    assert "folga" not in repr(payload)
    assert "Repor toalhas" not in repr(payload)


def test_cenario_2_5_prazo_alterado_avisa_o_responsavel(team: TasksTestApp) -> None:
    task_id = _create(team, "ana", assigneeId="bruno", dueDate="2026-12-20")
    team.notifications.published.clear()

    assert _patch(team, task_id, "ana", dueDate="2026-12-22", dueTime="15:00") == 200

    assert _notices(team) == [("tasks.dueDateChanged", "bruno", "ana")]


# --- 2.6 e 2.7: sem aviso ----------------------------------------------------------------


def test_cenario_2_6_quem_criou_conclui_a_que_enviou_sem_se_avisar(
    team: TasksTestApp,
) -> None:
    task_id = _create(team, "ana", assigneeId="bruno")
    team.notifications.published.clear()

    assert _status(team, task_id, "ana", "done") == 200

    assert _notices(team) == []


def test_cenario_2_6_concluir_o_proprio_lembrete_nao_avisa(team: TasksTestApp) -> None:
    task_id = _create(team, "ana")

    assert _status(team, task_id, "ana", "done") == 200

    assert _notices(team) == []


def test_cenario_2_7_reabrir_e_editar_titulo_nao_avisam(team: TasksTestApp) -> None:
    task_id = _create(team, "ana", assigneeId="bruno")
    assert _status(team, task_id, "bruno", "done") == 200
    team.notifications.published.clear()

    assert _status(team, task_id, "ana", "todo") == 200
    assert (
        _patch(team, task_id, "ana", title="Repor lencois", description="Andar 2")
        == 200
    )
    assert _status(team, task_id, "bruno", "inProgress") == 200

    assert _notices(team) == []


# --- Servico de Notificacoes fora do ar --------------------------------------------------


def test_servico_fora_nao_impede_a_acao_e_o_pedido_fica(team: TasksTestApp) -> None:
    team.notifications.down = True

    task_id = _create(team, "ana", assigneeId="bruno")

    [row] = _outbox(team)
    assert (row.event_key, row.attempts, row.last_error) == (
        f"{task_id}:tasks.taskAssigned:1",
        1,
        "network_error",
    )
    assert team.notifications.published == {}


def test_o_aviso_so_e_publicado_depois_da_resposta(team: TasksTestApp) -> None:
    """Com o Servico de Notificacoes lento, quem conclui a tarefa nao espera por ele."""

    task_id = _create(team, "ana", assigneeId="bruno")
    headers = {**full_token("bruno"), "If-Match": _version(team, task_id, "bruno")}
    steps: list[str] = []
    publish = team.notifications.publish

    def record_publish(*args: Any, **kwargs: Any) -> Any:
        steps.append("aviso publicado")
        return publish(*args, **kwargs)

    team.notifications.publish = record_publish  # type: ignore[method-assign]
    app = team.client.app

    async def record_response(scope: Any, receive: Any, send: Any) -> None:
        async def send_and_record(message: Any) -> None:
            await send(message)
            if message["type"] == "http.response.body" and message.get("body"):
                steps.append("resposta enviada")

        await app(scope, receive, send_and_record)

    response = TestClient(record_response).put(
        f"{URL}/{task_id}/status", json={"status": "done"}, headers=headers
    )

    assert response.status_code == 200
    assert steps == ["resposta enviada", "aviso publicado"]
    assert len(team.notifications.of_type("tasks.taskCompleted")) == 1
