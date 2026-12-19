"""Avisos de prazo no PostgreSQL, com relogio injetado (SPEC-037, T021; historia 1).

Rodam com `TASKS_TEST_POSTGRES_URL`. Fuso `America/Sao_Paulo` (UTC-3): o prazo de 10/12
sem hora tem a vespera em 09/12 as 12:00 UTC, o aviso do dia em 10/12 as 12:00 UTC e o
atraso em 11/12 as 12:00 UTC. As tarefas sao armadas em `NOW` (08/12, 15:00 UTC).
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, time, timedelta
from typing import Any

import pytest
from sqlalchemy import select
from stored_tasks import NOW, RETURNED_BY_BRUNO, build_task, freeze_clock, read, store
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

from tasks_api.api.dependencies import (
    build_immediate_notifications,
    build_notification_outbox_dispatcher,
)
from tasks_api.application.notice_publisher import to_event
from tasks_api.application.notification_outbox import OutboxPassReport
from tasks_api.application.publish_deadline_notices import (
    DeadlinePassReport,
    PublishDeadlineNotices,
)
from tasks_api.application.reconcile_assignees import ReconcileAssignees
from tasks_api.domain.deadline_notices import DeadlineStage, rearm
from tasks_api.domain.task import Task, TaskStatus
from tasks_api.domain.task_notices import TaskNotice
from tasks_api.infrastructure.database.models import NotificationOutboxModel
from tasks_api.infrastructure.postgres_notification_outbox import (
    PostgresNotificationOutboxWriter,
)
from tasks_api.infrastructure.postgres_task_repository import PostgresTaskRepository
from tasks_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

pytestmark = requires_postgres

TIME_ZONE = "America/Sao_Paulo"
DUE = date(2026, 12, 10)
EVE_AT = datetime.fromisoformat("2026-12-09T12:00:00+00:00")
TODAY_AT = datetime.fromisoformat("2026-12-10T12:00:00+00:00")
OVERDUE_AT = datetime.fromisoformat("2026-12-11T12:00:00+00:00")
DEADLINE_TYPES = ("tasks.dueEve", "tasks.dueToday", "tasks.taskOverdue")


def _pass(app: TasksTestApp, at: datetime) -> DeadlinePassReport:
    clock = lambda: at
    return PublishDeadlineNotices(
        PostgresUnitOfWork(app.session_factory),
        time_zone=TIME_ZONE,
        now=clock,
        notifications=build_immediate_notifications(
            app.session_factory, app.notifications, "test", clock
        ),
    ).run_pass("c-prazo")


def _task(app: TasksTestApp, **changes: Any) -> Task:
    task = build_task(**{"due_date": DUE, **changes})
    store(app.session_factory, task)
    return task


def _deadline_notices(app: TasksTestApp) -> list[tuple[str, str, str]]:
    return sorted(
        (event.type, event.recipients[0].user_id, event.item_id)
        for event in app.notifications.published.values()
        if event.type in DEADLINE_TYPES
    )


# --- 1.1 a 1.4 ---------------------------------------------------------------------------


def test_cenario_1_1_vespera_as_9h_do_dia_anterior(tasks_app: TasksTestApp) -> None:
    task = _task(tasks_app)

    assert _pass(tasks_app, EVE_AT - timedelta(minutes=1)).sent_by_type == {}
    report = _pass(tasks_app, EVE_AT + timedelta(seconds=30))

    assert dict(report.sent_by_type) == {"tasks.dueEve": 1}
    [event] = tasks_app.notifications.of_type("tasks.dueEve")
    assert (event.recipients[0].user_id, event.item_id, event.actor_id) == (
        "bruno",
        task.id,
        None,
    )
    # SC-001: o aviso leva o horario previsto e sai na passagem seguinte a ele.
    assert event.occurred_at == EVE_AT
    assert event.group_key == "tasks.dueEve:2026-12-09T12:00:00Z"
    assert event.event_key == f"{task.id}:tasks.dueEve:{int(NOW.timestamp())}"
    assert read(tasks_app, task.id).deadline_notice_stage == DeadlineStage.EVE
    with tasks_app.session_factory() as session:
        assert list(session.scalars(select(NotificationOutboxModel))) == []


def test_cenario_1_2_dia_do_prazo_sem_hora(tasks_app: TasksTestApp) -> None:
    task = _task(tasks_app, deadline_notice_stage=DeadlineStage.EVE)

    _pass(tasks_app, TODAY_AT)

    assert _deadline_notices(tasks_app) == [("tasks.dueToday", "bruno", task.id)]


def test_cenario_1_3_dia_do_prazo_com_hora_uma_hora_antes(
    tasks_app: TasksTestApp,
) -> None:
    # Prazo hoje as 15h locais (18:00 UTC): o aviso sai as 14h (17:00 UTC).
    task = _task(
        tasks_app, due_time=time(15, 0), deadline_notice_stage=DeadlineStage.EVE
    )
    fourteen = datetime.fromisoformat("2026-12-10T17:00:00+00:00")

    assert _pass(tasks_app, fourteen - timedelta(minutes=1)).sent_by_type == {}
    _pass(tasks_app, fourteen)

    [event] = tasks_app.notifications.of_type("tasks.dueToday")
    assert (event.item_id, event.occurred_at) == (task.id, fourteen)


def test_cenario_1_4_atraso_uma_vez_so(tasks_app: TasksTestApp) -> None:
    task = _task(
        tasks_app, due_time=time(15, 0), deadline_notice_stage=DeadlineStage.TODAY
    )
    due_at = datetime.fromisoformat("2026-12-10T18:00:00+00:00")

    _pass(tasks_app, due_at)
    second = _pass(tasks_app, due_at + timedelta(minutes=1))
    _pass(tasks_app, OVERDUE_AT + timedelta(days=1))

    assert _deadline_notices(tasks_app) == [("tasks.taskOverdue", "bruno", task.id)]
    # Na ultima etapa a tarefa sai das candidatas.
    assert second.checked == 0
    assert read(tasks_app, task.id).deadline_notice_stage == DeadlineStage.OVERDUE


def test_atraso_do_prazo_sem_hora_as_9h_do_dia_seguinte(
    tasks_app: TasksTestApp,
) -> None:
    task = _task(tasks_app, deadline_notice_stage=DeadlineStage.TODAY)

    assert _pass(tasks_app, OVERDUE_AT - timedelta(minutes=1)).sent_by_type == {}
    _pass(tasks_app, OVERDUE_AT)

    assert _deadline_notices(tasks_app) == [("tasks.taskOverdue", "bruno", task.id)]


# --- 1.5 a 1.9 ---------------------------------------------------------------------------


def test_cenario_1_5_lembrete_avisa_quem_criou_tres_vezes(
    tasks_app: TasksTestApp,
) -> None:
    task = _task(tasks_app, assignee_id="ana")

    for at in (EVE_AT, TODAY_AT, OVERDUE_AT):
        _pass(tasks_app, at)

    assert _deadline_notices(tasks_app) == [
        ("tasks.dueEve", "ana", task.id),
        ("tasks.dueToday", "ana", task.id),
        ("tasks.taskOverdue", "ana", task.id),
    ]


def test_cenario_1_6_concluida_antes_do_horario_nao_avisa(
    tasks_app: TasksTestApp,
) -> None:
    _task(tasks_app, status=TaskStatus.DONE, completed_at=NOW)

    for at in (EVE_AT, TODAY_AT, OVERDUE_AT):
        assert _pass(tasks_app, at).checked == 0

    assert _deadline_notices(tasks_app) == []


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param(RETURNED_BY_BRUNO, id="devolvida"),
        pytest.param({"deleted_at": NOW}, id="excluida"),
    ],
)
def test_sc_004_devolvida_ou_excluida_nao_avisa(
    tasks_app: TasksTestApp, changes: dict[str, Any]
) -> None:
    _task(tasks_app, **changes)

    for at in (EVE_AT, TODAY_AT, OVERDUE_AT):
        assert _pass(tasks_app, at).checked == 0

    assert _deadline_notices(tasks_app) == []


def test_cenario_1_7_prazo_mudado_segue_o_novo(tasks_app: TasksTestApp) -> None:
    task = _task(tasks_app)
    tasks_app.users.put("ana", property_id="p-1", sector_id="s-1")
    tasks_app.users.put("bruno", property_id="p-1", sector_id="s-1")
    freeze_clock(tasks_app, NOW + timedelta(hours=1))
    response = tasks_app.client.patch(
        f"/api/v1/tasks/{task.id}",
        json={"dueDate": "2026-12-15"},
        headers={**full_token("ana"), "If-Match": '"v1"'},
    )
    assert response.status_code == 200, response.text

    # Os horarios do prazo antigo passam sem aviso.
    for at in (EVE_AT, TODAY_AT, OVERDUE_AT):
        _pass(tasks_app, at)
    assert _deadline_notices(tasks_app) == []

    _pass(tasks_app, datetime.fromisoformat("2026-12-14T12:00:00+00:00"))
    assert _deadline_notices(tasks_app) == [("tasks.dueEve", "bruno", task.id)]


def test_cenario_1_8_sem_prazo_nao_avisa(tasks_app: TasksTestApp) -> None:
    _task(tasks_app, due_date=None)

    for at in (EVE_AT, TODAY_AT, OVERDUE_AT):
        assert _pass(tasks_app, at).checked == 0

    assert _deadline_notices(tasks_app) == []


def test_cenario_1_9_reaberta_volta_a_avisar(tasks_app: TasksTestApp) -> None:
    task = _task(
        tasks_app,
        status=TaskStatus.DONE,
        completed_at=NOW,
        deadline_notice_stage=DeadlineStage.EVE,
    )
    freeze_clock(tasks_app, NOW + timedelta(hours=1))
    response = tasks_app.client.put(
        f"/api/v1/tasks/{task.id}/status",
        json={"status": "todo"},
        headers={**full_token("ana"), "If-Match": '"v1"'},
    )
    assert response.status_code == 200, response.text
    assert read(tasks_app, task.id).deadline_notice_stage == DeadlineStage.NONE

    _pass(tasks_app, EVE_AT)

    assert _deadline_notices(tasks_app) == [("tasks.dueEve", "bruno", task.id)]


# --- Casos de borda ----------------------------------------------------------------------


def test_horario_que_ja_passou_nao_sai_atrasado(tasks_app: TasksTestApp) -> None:
    # Criada as 10h locais do dia 09 (13:00 UTC), com prazo para o dia 10: perde a vespera.
    created = datetime.fromisoformat("2026-12-09T13:00:00+00:00")
    task = _task(
        tasks_app, notice_anchor_at=created, created_at=created, updated_at=created
    )

    report = _pass(tasks_app, created + timedelta(minutes=1))

    assert report.sent_by_type == {}
    assert dict(report.skipped_late_by_type) == {"tasks.dueEve": 1}
    _pass(tasks_app, TODAY_AT)
    assert _deadline_notices(tasks_app) == [("tasks.dueToday", "bruno", task.id)]


def test_rotina_parada_mais_de_2_horas_nao_manda_atrasado(
    tasks_app: TasksTestApp,
) -> None:
    _task(tasks_app)

    report = _pass(tasks_app, EVE_AT + timedelta(hours=2, minutes=1))

    assert report.sent_by_type == {}
    assert _deadline_notices(tasks_app) == []


def test_rotina_parada_manda_so_a_etapa_mais_avancada(tasks_app: TasksTestApp) -> None:
    task = _task(tasks_app)

    _pass(tasks_app, TODAY_AT + timedelta(minutes=30))

    assert _deadline_notices(tasks_app) == [("tasks.dueToday", "bruno", task.id)]
    assert read(tasks_app, task.id).deadline_notice_stage == DeadlineStage.TODAY


def test_criada_com_prazo_no_passado_nao_recebe_atraso(tasks_app: TasksTestApp) -> None:
    # Prazo do dia 07 sem hora, armada no dia 08: os horarios sao todos antes da ancora.
    _task(tasks_app, due_date=date(2026, 12, 7))

    report = _pass(tasks_app, NOW + timedelta(minutes=1))

    assert report.sent_by_type == {}
    assert _deadline_notices(tasks_app) == []


def test_varias_tarefas_do_mesmo_horario_saem_com_o_mesmo_grupo(
    tasks_app: TasksTestApp,
) -> None:
    for _ in range(3):
        _task(tasks_app)

    _pass(tasks_app, EVE_AT)

    events = tasks_app.notifications.of_type("tasks.dueEve")
    assert len(events) == 3
    assert {event.group_key for event in events} == {
        "tasks.dueEve:2026-12-09T12:00:00Z"
    }


def test_responsavel_transferido_os_avisos_passam_a_quem_criou(
    tasks_app: TasksTestApp,
) -> None:
    task = _task(tasks_app, assignee_property_id="p-1", assignee_sector_id="s-1")
    tasks_app.users.put("ana", property_id="p-1", sector_id="s-1")
    tasks_app.users.put("bruno", property_id="p-2", sector_id="s-1")
    transfer_at = NOW + timedelta(hours=1)

    ReconcileAssignees(
        PostgresUnitOfWork(tasks_app.session_factory),
        tasks_app.audit,
        tasks_app.users,
        tasks_app.managers,
        now=lambda: transfer_at,
    ).run_pass("c-reconciliacao")
    assert read(tasks_app, task.id).assignee_id == "ana"

    _pass(tasks_app, EVE_AT)

    assert _deadline_notices(tasks_app) == [("tasks.dueEve", "ana", task.id)]


def test_servico_fora_a_etapa_fica_gravada_e_o_pedido_espera(
    tasks_app: TasksTestApp,
) -> None:
    task = _task(tasks_app)
    tasks_app.notifications.down = True

    _pass(tasks_app, EVE_AT)
    _pass(tasks_app, EVE_AT + timedelta(minutes=1))

    # A segunda passagem nao grava outro pedido: a etapa ja foi tratada.
    with tasks_app.session_factory() as session:
        [row] = list(session.scalars(select(NotificationOutboxModel)))
    assert row.event_type == "tasks.dueEve"
    assert read(tasks_app, task.id).deadline_notice_stage == DeadlineStage.EVE


# --- O pedido que espera repeticao e conferido de novo (FR-002, FR-003 e SC-004) ---------


def _retry(app: TasksTestApp, at: datetime) -> OutboxPassReport:
    """Passagem da rotina do pedido de envio, com o Servico de Notificacoes de volta."""

    app.notifications.down = False
    return build_notification_outbox_dispatcher(
        app.session_factory, app.notifications, lambda: at
    ).run_pass("c-repeticao")


def _waiting_eve(app: TasksTestApp, **changes: Any) -> Task:
    """Tarefa com o aviso de vespera gravado e nao aceito: o servico estava fora."""

    task = _task(app, **changes)
    app.notifications.down = True
    _pass(app, EVE_AT)
    assert len(_waiting(app)) == 1
    return task


def _waiting(app: TasksTestApp) -> list[NotificationOutboxModel]:
    with app.session_factory() as session:
        return list(session.scalars(select(NotificationOutboxModel)))


def _change(app: TasksTestApp, task: Task, **changes: Any) -> None:
    current = read(app, task.id)
    with app.session_factory.begin() as session:
        PostgresTaskRepository(session).save_if_version(
            replace(current, **changes), current.version
        )


def test_o_pedido_que_ainda_vale_sai_na_repeticao(tasks_app: TasksTestApp) -> None:
    task = _waiting_eve(tasks_app)

    report = _retry(tasks_app, EVE_AT + timedelta(hours=2))

    assert report.discarded == []
    assert _deadline_notices(tasks_app) == [("tasks.dueEve", "bruno", task.id)]
    assert _waiting(tasks_app) == []


@pytest.mark.parametrize(
    "changes",
    [
        {"status": TaskStatus.DONE, "completed_at": EVE_AT},
        RETURNED_BY_BRUNO,
        {"due_date": date(2026, 12, 20), "notice_anchor_at": EVE_AT + timedelta(minutes=1)},
        {"due_date": None, "notice_anchor_at": EVE_AT + timedelta(minutes=1)},
        {"assignee_id": "carla", "notice_anchor_at": EVE_AT + timedelta(minutes=1)},
        {"deleted_at": EVE_AT, "deletion_reason": "deleted_by_creator"},
    ],
    ids=["concluida", "devolvida", "outro-prazo", "sem-prazo", "outra-pessoa", "excluida"],
)
def test_o_pedido_que_deixou_de_valer_e_apagado_sem_publicar(
    tasks_app: TasksTestApp, changes: dict[str, Any]
) -> None:
    task = _waiting_eve(tasks_app)
    _change(tasks_app, task, **changes)

    report = _retry(tasks_app, EVE_AT + timedelta(minutes=5))

    assert report.discarded == [f"{task.id}:tasks.dueEve:{int(NOW.timestamp())}"]
    assert report.published == []
    assert _deadline_notices(tasks_app) == []
    assert _waiting(tasks_app) == []


def test_o_aviso_vencido_pela_etapa_seguinte_nao_sai_na_repeticao(
    tasks_app: TasksTestApp,
) -> None:
    # Prazo hoje as 15h locais: "vence hoje" as 17:00 UTC e "venceu" as 18:00 UTC, com o
    # servico fora nas duas passagens. Na volta sai so o atraso (D7): o "vence hoje" nao
    # chega junto com ele, nem depois dele.
    task = _task(
        tasks_app, due_time=time(15, 0), deadline_notice_stage=DeadlineStage.EVE
    )
    fourteen = datetime.fromisoformat("2026-12-10T17:00:00+00:00")
    fifteen = fourteen + timedelta(hours=1)
    tasks_app.notifications.down = True
    _pass(tasks_app, fourteen)
    _pass(tasks_app, fifteen)
    assert sorted(row.event_type for row in _waiting(tasks_app)) == [
        "tasks.dueToday",
        "tasks.taskOverdue",
    ]

    report = _retry(tasks_app, fifteen + timedelta(minutes=10))

    assert report.discarded == [f"{task.id}:tasks.dueToday:{int(NOW.timestamp())}"]
    assert _deadline_notices(tasks_app) == [("tasks.taskOverdue", "bruno", task.id)]
    assert _waiting(tasks_app) == []


# --- A alteracao lida antes da rotina nao volta a etapa (D7; SPEC-036, D19) ---------------


def _save(app: TasksTestApp, task: Task, how: str, expected_version: int) -> None:
    with app.session_factory.begin() as session:
        repository = PostgresTaskRepository(session)
        if how == "save_if_version":
            repository.save_if_version(task, expected_version)
        else:
            repository.update(replace(task, version=expected_version + 1))


def _advance_stage(app: TasksTestApp, task: Task, stage: DeadlineStage) -> None:
    with app.session_factory.begin() as session:
        PostgresTaskRepository(session).set_deadline_notice_stage(task.id, stage)


@pytest.mark.parametrize("how", ["save_if_version", "update"])
def test_alteracao_lida_antes_da_rotina_nao_volta_a_etapa(
    tasks_app: TasksTestApp, how: str
) -> None:
    task = _task(tasks_app)
    stale = read(tasks_app, task.id)
    _advance_stage(tasks_app, task, DeadlineStage.TODAY)

    # Sem ancora nova: a etapa fica a do banco, e nao a lida antes da rotina.
    _save(tasks_app, replace(stale, title="Outro titulo"), how, stale.version)

    assert read(tasks_app, task.id).deadline_notice_stage == DeadlineStage.TODAY


@pytest.mark.parametrize("how", ["save_if_version", "update"])
def test_alteracao_que_rearma_zera_a_etapa(tasks_app: TasksTestApp, how: str) -> None:
    task = _task(tasks_app)
    stale = read(tasks_app, task.id)
    _advance_stage(tasks_app, task, DeadlineStage.TODAY)
    later = NOW + timedelta(hours=1)

    # Outro responsavel arma os avisos de novo (D5): ancora nova e etapa zero.
    _save(tasks_app, rearm(replace(stale, assignee_id="carla"), later), how, stale.version)

    saved = read(tasks_app, task.id)
    assert saved.deadline_notice_stage == DeadlineStage.NONE
    assert saved.notice_anchor_at == later


def test_o_horario_passado_ha_mais_de_2_horas_nao_sai_atrasado(
    tasks_app: TasksTestApp,
) -> None:
    _waiting_eve(tasks_app)

    report = _retry(tasks_app, EVE_AT + timedelta(hours=2, seconds=1))

    assert len(report.discarded) == 1
    assert _deadline_notices(tasks_app) == []
    assert _waiting(tasks_app) == []


def test_o_aviso_de_mudanca_sai_mesmo_com_a_tarefa_ja_concluida(
    tasks_app: TasksTestApp,
) -> None:
    task = _task(tasks_app, status=TaskStatus.DONE, completed_at=NOW)
    event = to_event(
        TaskNotice(
            type="tasks.taskCompleted",
            task_id=task.id,
            recipient_id="ana",
            actor_id="bruno",
            occurred_at=NOW,
            event_key=f"{task.id}:tasks.taskCompleted:2",
        )
    )
    with tasks_app.session_factory.begin() as session:
        PostgresNotificationOutboxWriter(session).stage(event, NOW)

    # Conta um fato que ja aconteceu: sai mesmo um dia depois (D3).
    report = _retry(tasks_app, NOW + timedelta(days=1))

    assert report.discarded == []
    assert report.published == [event.event_key]
