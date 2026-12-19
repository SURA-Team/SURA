"""Indicadores do Painel da equipe (SPEC-038, T011; cenarios 1.2 e 1.3, SC-003; D4 e D8)."""

from __future__ import annotations

from datetime import UTC, date, datetime, time

import pytest

from tasks_api.domain.team_indicators import concluded_on_time, on_time_percent

TZ = "America/Sao_Paulo"


@pytest.mark.parametrize(
    ("completed_at", "expected"),
    [
        # 18:00 em Sao Paulo e 21:00 UTC.
        (datetime(2026, 12, 10, 20, 59, tzinfo=UTC), True),
        (datetime(2026, 12, 10, 21, 0, 59, tzinfo=UTC), True),
        (datetime(2026, 12, 10, 21, 1, tzinfo=UTC), False),
    ],
    ids=["antes", "no-minuto-do-prazo", "minuto-seguinte"],
)
def test_com_hora_vale_ate_o_minuto_do_prazo(completed_at: datetime, expected: bool) -> None:
    assert concluded_on_time(date(2026, 12, 10), time(18, 0), completed_at, TZ) is expected


def test_sem_hora_vale_ate_o_fim_do_dia_no_fuso_de_referencia() -> None:
    due = date(2026, 12, 10)

    # 02:59 UTC do dia 11 ainda e dia 10 em Sao Paulo.
    assert concluded_on_time(due, None, datetime(2026, 12, 11, 2, 59, tzinfo=UTC), TZ)
    assert not concluded_on_time(due, None, datetime(2026, 12, 11, 3, 0, tzinfo=UTC), TZ)


@pytest.mark.parametrize(
    ("on_time", "with_due", "expected"),
    [(0, 0, None), (0, 3, 0), (3, 3, 100), (1, 3, 33), (2, 3, 67), (1, 2, 50), (5, 8, 63)],
)
def test_percentual_inteiro_com_a_metade_para_cima_e_nulo_sem_dado(
    on_time: int, with_due: int, expected: int | None
) -> None:
    assert on_time_percent(on_time, with_due) == expected
