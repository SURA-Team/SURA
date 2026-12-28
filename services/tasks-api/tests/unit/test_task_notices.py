"""Avisos do que muda na tarefa: tipo, destinatario e autor (SPEC-037, T013; cenarios 2.1 a
2.7; D8 e D9).

Regras puras de `domain/task_notices.py`. A pessoa nao e avisada da propria acao (2.6), e
a reabertura e a edicao do titulo ou da descricao nao avisam ninguem (2.7).
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date, time, timedelta

from stored_tasks import NOW, RETURNED_BY_BRUNO, build_task

from tasks_api.application.notice_publisher import to_event
from tasks_api.domain.task import TaskStatus
from tasks_api.domain.task_notices import (
    DUE_DATE_CHANGED,
    TASK_ASSIGNED,
    TASK_COMPLETED,
    TASK_REASSIGNED,
    TASK_RETURNED,
    TaskNotice,
    creation_notices,
    return_notices,
    status_notices,
    system_assignment_notices,
    update_notices,
)

LATER = NOW + timedelta(hours=1)


def _summary(notices: list[TaskNotice]) -> list[tuple[str, str, str | None]]:
    return [(notice.type, notice.recipient_id, notice.actor_id) for notice in notices]


def test_criar_para_um_colega_avisa_o_responsavel() -> None:
    task = build_task()

    [notice] = creation_notices(task)

    assert _summary([notice]) == [(TASK_ASSIGNED, "bruno", "ana")]
    assert notice.event_key == f"{task.id}:{TASK_ASSIGNED}:1"
    assert notice.occurred_at == NOW


def test_lembrete_nao_avisa_ninguem() -> None:
    assert creation_notices(build_task(assignee_id="ana")) == []


def test_trocar_o_responsavel_avisa_o_novo_e_o_antigo() -> None:
    # Cenarios 2.1 e 2.4.
    before = build_task()
    after = replace(before, assignee_id="carla", version=2)

    notices = update_notices(before, after, "ana", LATER)

    assert _summary(notices) == [
        (TASK_ASSIGNED, "carla", "ana"),
        (TASK_REASSIGNED, "bruno", "ana"),
    ]
    assert {notice.event_key for notice in notices} == {
        f"{after.id}:{TASK_ASSIGNED}:2",
        f"{after.id}:{TASK_REASSIGNED}:2",
    }


def test_quem_criou_pega_a_tarefa_para_si_so_o_antigo_e_avisado() -> None:
    before = build_task()
    after = replace(before, assignee_id="ana", version=2)

    assert _summary(update_notices(before, after, "ana", LATER)) == [
        (TASK_REASSIGNED, "bruno", "ana")
    ]


def test_atribuir_a_devolvida_avisa_so_o_novo_responsavel() -> None:
    before = build_task(**RETURNED_BY_BRUNO)
    after = replace(before, assignee_id="carla", returned_by=None, returned_at=None,
                    return_reason=None, version=2)

    assert _summary(update_notices(before, after, "ana", LATER)) == [
        (TASK_ASSIGNED, "carla", "ana")
    ]


def test_mudar_o_prazo_avisa_o_responsavel() -> None:
    # Cenario 2.5.
    before = build_task()
    after = replace(before, due_date=date(2026, 12, 20), due_time=time(10, 0), version=2)

    assert _summary(update_notices(before, after, "ana", LATER)) == [
        (DUE_DATE_CHANGED, "bruno", "ana")
    ]


def test_trocar_o_responsavel_e_o_prazo_juntos_so_avisa_a_atribuicao_ao_novo() -> None:
    before = build_task()
    after = replace(before, assignee_id="carla", due_date=date(2026, 12, 20), version=2)

    assert [notice.type for notice in update_notices(before, after, "ana", LATER)] == [
        TASK_ASSIGNED,
        TASK_REASSIGNED,
    ]


def test_mudar_o_prazo_da_devolvida_ou_do_proprio_lembrete_nao_avisa() -> None:
    returned = build_task(**RETURNED_BY_BRUNO)
    reminder = build_task(assignee_id="ana")
    for before in (returned, reminder):
        after = replace(before, due_date=date(2026, 12, 20), version=2)
        assert update_notices(before, after, "ana", LATER) == []


def test_cenario_2_7_titulo_e_descricao_nao_avisam() -> None:
    before = build_task()
    after = replace(before, title="Outro titulo", description="Outra descricao", version=2)

    assert update_notices(before, after, "ana", LATER) == []


def test_concluir_avisa_quem_criou() -> None:
    # Cenario 2.2.
    before = build_task()
    after = replace(before, status=TaskStatus.DONE, completed_at=LATER, version=2)

    [notice] = status_notices(before, after, "bruno", LATER)

    assert _summary([notice]) == [(TASK_COMPLETED, "ana", "bruno")]


def test_cenario_2_6_a_propria_acao_nao_avisa() -> None:
    # Quem criou conclui a tarefa que enviou; o lembrete e concluido por quem o criou.
    sent = build_task()
    reminder = build_task(assignee_id="ana")
    for before in (sent, reminder):
        after = replace(before, status=TaskStatus.DONE, completed_at=LATER, version=2)
        assert status_notices(before, after, "ana", LATER) == []


def test_cenario_2_7_reabrir_e_andamento_nao_avisam() -> None:
    done = build_task(status=TaskStatus.DONE, completed_at=NOW)
    reopened = replace(done, status=TaskStatus.TODO, completed_at=None, version=2)
    todo = build_task()
    started = replace(todo, status=TaskStatus.IN_PROGRESS, version=2)

    assert status_notices(done, reopened, "ana", LATER) == []
    assert status_notices(todo, started, "bruno", LATER) == []


def test_devolver_avisa_quem_criou_sem_o_motivo() -> None:
    # Cenario 2.3: o motivo aparece ao abrir a tarefa, nunca no aviso (D2).
    after = build_task(**RETURNED_BY_BRUNO, version=2)

    [notice] = return_notices(after, "bruno", LATER)

    assert _summary([notice]) == [(TASK_RETURNED, "ana", "bruno")]
    payload = to_event(notice).to_payload()
    assert "params" not in payload
    assert "Estou de folga" not in str(payload)


def test_transferencia_pelo_sistema_avisa_o_novo_sem_autor() -> None:
    # Cenario 2.1: a reconciliacao passa a tarefa ao gestor.
    before = build_task()
    after = replace(before, assignee_id="gestora", version=2, updated_at=LATER)

    [notice] = system_assignment_notices(before, after)

    assert _summary([notice]) == [(TASK_ASSIGNED, "gestora", None)]
    assert notice.occurred_at == LATER


def test_reconciliacao_sem_troca_de_responsavel_nao_avisa() -> None:
    before = build_task()
    after = replace(before, assignee_property_id="p-2")

    assert system_assignment_notices(before, after) == []


def test_evento_so_tem_identificadores() -> None:
    task = build_task(title="Repor o frigobar", description="Quartos 401 a 412")
    [notice] = creation_notices(task)

    payload = to_event(notice).to_payload()

    assert payload == {
        "eventKey": f"{task.id}:{TASK_ASSIGNED}:1",
        "type": TASK_ASSIGNED,
        "occurredAt": "2026-12-08T15:00:00Z",
        "recipients": [{"userId": "bruno"}],
        "itemId": task.id,
        "actorId": "ana",
    }
