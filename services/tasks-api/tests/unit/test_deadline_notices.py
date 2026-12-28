"""Etapas e horarios dos avisos de prazo (SPEC-037, T020; cenarios 1.2, 1.3 e 1.7; D6 e D7).

Regra pura, com o relogio e o fuso informados. Os horarios estao no fuso de Sao Paulo
(UTC-3), o padrao de `TASKS_TIME_ZONE`. Casos de borda do `spec.md`: o horario que ja
passou na criacao nao sai, a tarefa criada com prazo no passado nao recebe aviso de atraso,
e o horario passado ha mais de 2 horas nao sai atrasado.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest

from tasks_api.domain.deadline_notices import (
    DUE_EVE,
    DUE_TODAY,
    TASK_OVERDUE,
    DeadlineStage,
    deadline_window_end,
    decide_deadline_notice,
    stage_times,
)

TZ = "America/Sao_Paulo"
ZONE = ZoneInfo(TZ)
DUE = date(2026, 12, 10)


def local(day: int, hour: int, minute: int = 0, month: int = 12) -> datetime:
    return datetime(2026, month, day, hour, minute, tzinfo=ZONE)


# Ancora antiga: a tarefa foi criada bem antes de qualquer horario.
OLD_ANCHOR = local(1, 8)


def decide(
    now: datetime,
    *,
    due_date: date | None = DUE,
    due_time: time | None = None,
    anchor: datetime = OLD_ANCHOR,
    stage: int = 0,
):
    return decide_deadline_notice(
        due_date=due_date,
        due_time=due_time,
        anchor=anchor,
        stage=stage,
        now=now,
        time_zone=TZ,
    )


def test_horarios_sem_hora_no_prazo() -> None:
    times = stage_times(DUE, None, TZ)

    assert times == {
        DeadlineStage.EVE: local(9, 9),
        DeadlineStage.TODAY: local(10, 9),
        # Pendencia P2 do plano: o atraso do prazo sem hora sai as 9h do dia seguinte.
        DeadlineStage.OVERDUE: local(11, 9),
    }


def test_horarios_com_hora_no_prazo() -> None:
    times = stage_times(DUE, time(15, 0), TZ)

    assert times == {
        DeadlineStage.EVE: local(9, 9),
        DeadlineStage.TODAY: local(10, 14),
        DeadlineStage.OVERDUE: local(10, 15),
    }


def test_uma_hora_antes_e_de_relogio_no_dia_do_horario_de_verao() -> None:
    # Nova York adianta o relogio as 2h de 08/03/2026: o prazo as 3h30 (EDT, 07:30 UTC)
    # avisa as 06:30 UTC, 1 hora antes de verdade, e nao no mesmo instante do prazo.
    times = stage_times(date(2026, 3, 8), time(3, 30), "America/New_York")

    assert times[DeadlineStage.OVERDUE] == datetime(2026, 3, 8, 7, 30, tzinfo=UTC)
    assert times[DeadlineStage.TODAY] == datetime(2026, 3, 8, 6, 30, tzinfo=UTC)


def test_prazo_logo_depois_da_meia_noite_avisa_o_dia_na_noite_anterior() -> None:
    times = stage_times(DUE, time(0, 30), TZ)

    assert times[DeadlineStage.EVE] < times[DeadlineStage.TODAY] == local(9, 23, 30)
    assert times[DeadlineStage.OVERDUE] == local(10, 0, 30)


def test_vespera_as_9h_do_dia_anterior() -> None:
    # Cenario 1.1 no dominio: prazo amanha, 9h de hoje.
    assert decide(local(9, 8, 59)) is None
    decision = decide(local(9, 9))

    assert decision is not None
    assert (decision.send, decision.record) == (DeadlineStage.EVE, DeadlineStage.EVE)
    assert decision.notification_type == DUE_EVE
    assert decision.scheduled_at == local(9, 9)


def test_cenario_1_2_prazo_hoje_sem_hora_avisa_as_9h() -> None:
    decision = decide(local(10, 9, 1), stage=DeadlineStage.EVE)

    assert decision is not None
    assert decision.notification_type == DUE_TODAY
    assert decision.scheduled_at == local(10, 9)


def test_cenario_1_3_prazo_hoje_as_15h_avisa_as_14h() -> None:
    assert decide(local(10, 13, 59), due_time=time(15, 0), stage=1) is None
    decision = decide(local(10, 14), due_time=time(15, 0), stage=1)

    assert decision is not None
    assert decision.notification_type == DUE_TODAY
    assert decision.scheduled_at == local(10, 14)


def test_atraso_quando_o_prazo_vence() -> None:
    decision = decide(local(10, 15), due_time=time(15, 0), stage=2)

    assert decision is not None
    assert decision.notification_type == TASK_OVERDUE
    assert decision.record is DeadlineStage.OVERDUE


def test_etapa_ja_tratada_nao_volta() -> None:
    # Cenario 1.4 no dominio: depois do atraso gravado, nada mais sai.
    assert decide(local(11, 10), stage=DeadlineStage.OVERDUE) is None
    assert decide(local(9, 9, 30), stage=DeadlineStage.EVE) is None


def test_sem_prazo_nada_sai() -> None:
    # Cenario 1.8.
    assert decide(local(20, 9), due_date=None) is None


def test_horario_que_ja_passou_na_criacao_nao_sai() -> None:
    # Tarefa criada as 10h com prazo para amanha: a vespera das 9h ja passou.
    decision = decide(local(9, 10, 1), anchor=local(9, 10))

    assert decision is not None
    assert (decision.send, decision.record) == (None, DeadlineStage.EVE)
    # O aviso do dia, que ainda vira, sai normalmente.
    decision = decide(local(10, 9), anchor=local(9, 10), stage=DeadlineStage.EVE)
    assert decision is not None and decision.notification_type == DUE_TODAY


def test_tarefa_criada_com_prazo_no_passado_nao_recebe_atraso() -> None:
    created = local(12, 10)

    decision = decide(created + timedelta(minutes=1), anchor=created)

    assert decision is not None
    assert (decision.send, decision.record) == (None, DeadlineStage.OVERDUE)


@pytest.mark.parametrize(
    ("late", "sent"),
    [(timedelta(hours=2), True), (timedelta(hours=2, minutes=1), False)],
)
def test_tolerancia_de_2_horas(late: timedelta, sent: bool) -> None:
    decision = decide(local(9, 9) + late)

    assert decision is not None
    assert decision.record is DeadlineStage.EVE
    assert (decision.send is not None) is sent


def test_rotina_parada_nao_manda_a_vespera_depois_do_atraso() -> None:
    # A rotina ficou fora do ar da vespera ate o atraso: sai so o atraso.
    decision = decide(local(10, 15, 30), due_time=time(15, 0))

    assert decision is not None
    assert (decision.send, decision.record) == (DeadlineStage.OVERDUE, DeadlineStage.OVERDUE)


def test_cenario_1_7_ancora_nova_reinicia_os_horarios() -> None:
    # O prazo mudou as 12h do dia 9 para o dia 15: a ancora e a etapa voltam ao comeco, e
    # os horarios seguem o prazo novo.
    decision = decide(
        local(14, 9), due_date=date(2026, 12, 15), anchor=local(9, 12), stage=0
    )

    assert decision is not None
    assert decision.notification_type == DUE_EVE
    assert decision.scheduled_at == local(14, 9)


def test_janela_das_candidatas_vai_ate_amanha_no_fuso() -> None:
    # 01h UTC do dia 10 ainda e dia 9 em Sao Paulo.
    now = datetime(2026, 12, 10, 1, 0, tzinfo=ZoneInfo("UTC"))

    assert deadline_window_end(now, TZ) == date(2026, 12, 10)
