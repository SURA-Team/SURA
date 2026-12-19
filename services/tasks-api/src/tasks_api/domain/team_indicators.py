"""Indicadores do Painel da equipe (SPEC-038, T016; D4 e D8; data-model.md, "Dominio").

Funcoes puras, sem banco nem relogio. "Concluidas no prazo (%)" divide as concluidas ate o
prazo pelas concluidas com prazo, nos ultimos 30 dias; as sem prazo ficam fora da conta, e
sem nenhuma concluida com prazo o percentual e nulo, e nao 0 (FR-004).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time
from zoneinfo import ZoneInfo


@dataclass(frozen=True, slots=True)
class TeamIndicators:
    open: int
    overdue: int
    completed_last_30_days: int
    on_time_percent: int | None


def concluded_on_time(
    due_date: date, due_time: time | None, completed_at: datetime, time_zone: str
) -> bool:
    """Se a tarefa foi concluida ate o prazo, no fuso de referencia.

    Com hora, ate o minuto do prazo; sem hora, ate o fim do dia do prazo (D4), a mesma
    regra do atraso (`is_overdue`).
    """

    local = completed_at.astimezone(ZoneInfo(time_zone))
    if due_time is None:
        return local.date() <= due_date
    minute = local.replace(second=0, microsecond=0, tzinfo=None)
    return minute <= datetime.combine(due_date, due_time)


def on_time_percent(on_time: int, with_due: int) -> int | None:
    """Inteiro de 0 a 100, arredondado ao mais proximo, com a metade para cima (D8); nulo
    quando nenhuma concluida tem prazo."""

    if with_due == 0:
        return None
    return (on_time * 200 + with_due) // (with_due * 2)
