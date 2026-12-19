"""Evento publicado em `publishNotifications` contra o contrato (SPEC-037, T015; D2, SC-003).

Monta os avisos de mudanca e de prazo pelas regras do dominio, publica pelo cliente real do
tasks-api (com o transporte HTTP em memoria) e confere o corpo enviado contra
`PublishNotificationsInput` de `docs/04-contratos/openapi/notificacoes.openapi.yaml`. O
evento leva so identificadores: nunca o titulo, a descricao nem o motivo da devolucao.
"""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, date, datetime, time
from typing import Any

import httpx
from contract_schema import assert_matches_notifications
from stored_tasks import NOW, build_task

from tasks_api.application.notice_publisher import to_event
from tasks_api.application.publish_deadline_notices import deadline_notice
from tasks_api.domain.deadline_notices import decide_deadline_notice
from tasks_api.domain.task import TaskStatus
from tasks_api.domain.task_notices import (
    TaskNotice,
    creation_notices,
    return_notices,
    status_notices,
    system_assignment_notices,
    update_notices,
)
from tasks_api.infrastructure.clients.notifications_api_publisher import (
    build_notifications_publisher,
)
from tasks_api.settings import load_tasks_settings

SECRET_TITLE = "Titulo secreto da tarefa"
SECRET_DESCRIPTION = "Descricao que nao pode sair"
SECRET_REASON = "Motivo que nao pode sair"


def _all_notices() -> list[TaskNotice]:
    task = build_task(
        title=SECRET_TITLE,
        description=SECRET_DESCRIPTION,
        due_date=date(2026, 12, 10),
        due_time=time(15, 0),
    )
    later = replace(task, version=2, updated_at=NOW)
    returned = replace(
        later, assignee_id=None, return_reason=SECRET_REASON, returned_by="bruno"
    )
    # As tres etapas: vespera as 9h, dia 1 hora antes do prazo e atraso na hora do prazo
    # (15h em Sao Paulo, 18h UTC).
    deadlines: list[TaskNotice] = []
    for stage, now in (
        (0, datetime(2026, 12, 9, 12, 0, tzinfo=UTC)),
        (1, datetime(2026, 12, 10, 17, 0, tzinfo=UTC)),
        (2, datetime(2026, 12, 10, 18, 0, tzinfo=UTC)),
    ):
        decision = decide_deadline_notice(
            due_date=task.due_date,
            due_time=task.due_time,
            anchor=NOW,
            stage=stage,
            now=now,
            time_zone="America/Sao_Paulo",
        )
        assert decision is not None
        deadline = deadline_notice(task, decision)
        assert deadline is not None
        deadlines.append(deadline)
    return [
        *creation_notices(task),
        *update_notices(task, replace(later, assignee_id="carla"), "ana", NOW),
        *update_notices(task, replace(later, due_date=date(2026, 12, 11)), "ana", NOW),
        *status_notices(task, replace(later, status=TaskStatus.DONE), "bruno", NOW),
        *return_notices(returned, "bruno", NOW),
        *system_assignment_notices(task, replace(later, assignee_id="gestora")),
        *deadlines,
    ]


def _sent_bodies(notices: list[TaskNotice]) -> list[dict[str, Any]]:
    bodies: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/v1/notifications/events"
        body = json.loads(request.content)
        bodies.append(body)
        results = [
            {"eventKey": event["eventKey"], "outcome": "accepted"}
            for event in body["events"]
        ]
        return httpx.Response(202, json={"success": True, "data": {"results": results}})

    settings = load_tasks_settings(
        {"NOTIFICATIONS_API_BASE_URL": "http://notificacoes/api/v1"}
    )
    publisher = build_notifications_publisher(
        settings, None, httpx.MockTransport(handler)
    )
    results = publisher.publish([to_event(notice) for notice in notices], "c-1")
    assert {result.outcome.value for result in results} == {"accepted"}
    return bodies


def test_os_eventos_de_tarefa_seguem_o_contrato() -> None:
    notices = _all_notices()

    [body] = _sent_bodies(notices)

    assert_matches_notifications(body, "PublishNotificationsInput")
    # Os oito tipos da SPEC-037 (D2) passam pelo contrato.
    assert sorted({event["type"] for event in body["events"]}) == [
        "tasks.dueDateChanged",
        "tasks.dueEve",
        "tasks.dueToday",
        "tasks.taskAssigned",
        "tasks.taskCompleted",
        "tasks.taskOverdue",
        "tasks.taskReassigned",
        "tasks.taskReturned",
    ]


def test_sc_003_o_evento_nao_leva_titulo_descricao_nem_motivo() -> None:
    [body] = _sent_bodies(_all_notices())

    sent = json.dumps(body, ensure_ascii=False)
    for secret in (SECRET_TITLE, SECRET_DESCRIPTION, SECRET_REASON):
        assert secret not in sent
    assert all("params" not in event for event in body["events"])


def test_aviso_de_prazo_leva_grupo_e_nao_leva_autor() -> None:
    [body] = _sent_bodies(_all_notices())

    [deadline] = [event for event in body["events"] if event["type"] == "tasks.dueEve"]
    assert "actorId" not in deadline
    assert deadline["groupKey"] == "tasks.dueEve:2026-12-09T12:00:00Z"
    assert deadline["occurredAt"].startswith("2026-12-09T12:00:00")


def test_aviso_do_sistema_nao_leva_autor() -> None:
    [body] = _sent_bodies(_all_notices())

    system = [
        event
        for event in body["events"]
        if event["type"] == "tasks.taskAssigned"
        and event["recipients"][0]["userId"] == "gestora"
    ]
    assert len(system) == 1
    assert "actorId" not in system[0]
