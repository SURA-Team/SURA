"""Regras puras de leitura de Minhas tarefas (SPEC-036, T010; D5 e D11)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, date, datetime, time, timedelta

import pytest

from tasks_api.domain.task import (
    RETURN_REASON_MAX_LENGTH,
    DueGroup,
    InvalidTaskFieldError,
    Task,
    TaskStatus,
    due_group,
    due_sort_key,
    is_returned,
    new_task,
    normalize_return_reason,
)

TZ = "America/Sao_Paulo"
# 2026-12-08 15:30:20 em Sao Paulo (UTC-3).
NOW = datetime(2026, 12, 8, 18, 30, 20, tzinfo=UTC)
YESTERDAY, TODAY, TOMORROW = date(2026, 12, 7), date(2026, 12, 8), date(2026, 12, 9)


def _task(**values: object) -> Task:
    return replace(
        new_task(task_id="t-1", title="Conferir", created_by="u-1", idempotency_key="k", now=NOW),
        **values,
    )


# Grupo (cenarios 1.2 e 1.3)


@pytest.mark.parametrize(
    ("due_date", "due_time", "group"),
    [
        (YESTERDAY, None, DueGroup.OVERDUE),
        (YESTERDAY, time(23, 59), DueGroup.OVERDUE),
        (TODAY, None, DueGroup.TODAY),
        (TODAY, time(15, 29), DueGroup.OVERDUE),
        # No proprio minuto do prazo ainda nao esta atrasada (SPEC-035, D7).
        (TODAY, time(15, 30), DueGroup.TODAY),
        (TODAY, time(18, 0), DueGroup.TODAY),
        (TOMORROW, None, DueGroup.UPCOMING),
        (TOMORROW, time(8, 0), DueGroup.UPCOMING),
        (None, None, DueGroup.NO_DUE_DATE),
    ],
)
def test_grupo_pelo_prazo(
    due_date: date | None, due_time: time | None, group: DueGroup
) -> None:
    assert due_group(_task(due_date=due_date, due_time=due_time), NOW, TZ) is group


def test_prazo_so_com_data_e_hoje_o_dia_todo_e_atrasa_amanha() -> None:
    task = _task(due_date=TODAY)
    # 00:00 e 23:59 de hoje e 00:00 de amanha, em Sao Paulo: o dia e o local, nao o UTC.
    first_minute = datetime(2026, 12, 8, 3, 0, tzinfo=UTC)
    last_minute = datetime(2026, 12, 9, 2, 59, tzinfo=UTC)
    tomorrow = datetime(2026, 12, 9, 3, 0, tzinfo=UTC)

    assert due_group(task, first_minute, TZ) is DueGroup.TODAY
    assert due_group(task, last_minute, TZ) is DueGroup.TODAY
    assert due_group(task, tomorrow, TZ) is DueGroup.OVERDUE


def test_concluida_nao_tem_grupo() -> None:
    task = _task(due_date=YESTERDAY, status=TaskStatus.DONE, completed_at=NOW)

    assert due_group(task, NOW, TZ) is None


def test_em_andamento_tem_grupo() -> None:
    task = _task(due_date=TOMORROW, status=TaskStatus.IN_PROGRESS)

    assert due_group(task, NOW, TZ) is DueGroup.UPCOMING


# Ordem dentro do grupo (FR-003, DEC-051 q2)


def test_ordem_segue_o_prazo_com_o_sem_hora_no_fim_do_dia() -> None:
    later = NOW + timedelta(minutes=1)
    expected = [
        _task(id="manha", due_date=TOMORROW, due_time=time(8, 0)),
        _task(id="noite", due_date=TOMORROW, due_time=time(23, 59)),
        _task(id="sem-hora", due_date=TOMORROW),
        _task(id="sem-hora-criada-depois", due_date=TOMORROW, created_at=later),
        _task(id="depois-de-amanha", due_date=date(2026, 12, 10), due_time=time(7, 0)),
    ]

    shuffled = [expected[index] for index in (3, 0, 4, 2, 1)]
    ordered = sorted(shuffled, key=due_sort_key)

    assert [task.id for task in ordered] == [task.id for task in expected]


def test_atrasada_ha_mais_tempo_vem_primeiro() -> None:
    older = _task(id="antiga", due_date=date(2026, 12, 1))
    newer = _task(id="recente", due_date=YESTERDAY)

    assert sorted([newer, older], key=due_sort_key) == [older, newer]


def test_sem_prazo_segue_a_criacao() -> None:
    older = _task(id="antiga")
    newer = _task(id="nova", created_at=NOW + timedelta(hours=1))

    assert sorted([newer, older], key=due_sort_key) == [older, newer]


# Devolucao


def test_devolvida_e_a_sem_responsavel_e_nao_e_lembrete() -> None:
    returned = _task(
        assignee_id=None, returned_by="u-2", returned_at=NOW, return_reason="Estou de folga"
    )

    assert is_returned(returned) is True
    assert returned.reminder is False
    assert is_returned(_task()) is False


def test_tarefa_nova_nasce_na_versao_1() -> None:
    assert _task().version == 1


def test_motivo_e_aparado() -> None:
    assert normalize_return_reason("  Estou de folga.\n") == "Estou de folga."


@pytest.mark.parametrize("reason", ["", "   ", "\n\t"])
def test_motivo_vazio_ou_so_espacos_e_recusado_como_obrigatorio(reason: str) -> None:
    with pytest.raises(InvalidTaskFieldError) as exc_info:
        normalize_return_reason(reason)

    assert (exc_info.value.field, exc_info.value.reason) == ("reason", "required")


def test_motivo_no_limite_e_aceito_e_acima_e_recusado() -> None:
    limit = "x" * RETURN_REASON_MAX_LENGTH

    assert normalize_return_reason(f"  {limit}  ") == limit
    with pytest.raises(InvalidTaskFieldError) as exc_info:
        normalize_return_reason(limit + "x")
    assert (exc_info.value.field, exc_info.value.reason) == ("reason", "invalid_format")
