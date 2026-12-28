"""Regras puras do silêncio da conversa (SPEC-028, pesquisa R1, decisão D1; DEC-006 q3).

- `MuteDuration`: 8 horas, 1 semana (7 dias) ou sempre (`MuteDuration` do contrato);
- `mute_until`: o fim do prazo, contado do momento do pedido pelo relógio do servidor. O
  caso de uso usa a hora do banco; a regra só soma o intervalo. `always` não vence;
- `ConversationMute`: o silêncio de um período de participação; vale enquanto o prazo
  não acabou. O vencido não é apagado: só deixa de valer, e o próximo silêncio o
  substitui. O silêncio termina com o período: quem sai e volta começa sem silêncio.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum


class MuteDuration(StrEnum):
    """Período do silêncio (`MuteDuration` do contrato)."""

    EIGHT_HOURS = "eightHours"
    ONE_WEEK = "oneWeek"
    ALWAYS = "always"


MUTE_DURATION_INTERVALS: dict[MuteDuration, timedelta | None] = {
    MuteDuration.EIGHT_HOURS: timedelta(hours=8),
    MuteDuration.ONE_WEEK: timedelta(days=7),
    MuteDuration.ALWAYS: None,
}


def mute_until(duration: MuteDuration, muted_at: datetime) -> datetime | None:
    """Fim do silêncio: `muted_at` + 8 horas ou + 7 dias; nada em `always`."""

    interval = MUTE_DURATION_INTERVALS[duration]
    return None if interval is None else muted_at + interval


@dataclass(frozen=True, slots=True)
class ConversationMute:
    """Silêncio de uma conversa para um colaborador (`ConversationMute` do contrato)."""

    duration: MuteDuration
    until: datetime | None

    def __post_init__(self) -> None:
        # O mesmo `CHECK` da tabela: `until` nulo só em `always`.
        if (self.until is None) != (self.duration is MuteDuration.ALWAYS):
            raise ValueError("O fim do silêncio só falta em `always`.")

    def is_active(self, now: datetime) -> bool:
        """Vale agora: `always`, ou o prazo ainda não acabou."""

        return self.until is None or self.until > now
