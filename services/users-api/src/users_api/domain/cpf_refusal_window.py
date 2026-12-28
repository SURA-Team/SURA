"""Janela do limite de recusas por CPF em uso no autocadastro (ADR-057, SPEC-017).

O servico conta, por usuario, as recusas por `USER_CPF_ALREADY_IN_USE`. Com 5 recusas
contadas na janela, `completeMyRegistration` e recusado com `USER_CPF_ATTEMPTS_EXCEEDED`,
antes de consultar o CPF, ate completar 24 horas da primeira recusa contada. Passada a
janela, a proxima recusa abre outra (janela fixa, pesquisa R4 da SPEC-017).

Regra pura: sem banco nem relogio. O repositorio le e grava as colunas
`cpf_refusals_count` e `cpf_refusals_window_started_at` de `users`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta

CPF_REFUSALS_LIMIT = 5
CPF_REFUSALS_WINDOW = timedelta(hours=24)


@dataclass(frozen=True, slots=True)
class CpfRefusalWindow:
    """Recusas contadas na janela atual e o horario da primeira delas."""

    count: int = 0
    started_at: datetime | None = None

    def _ends_at(self) -> datetime | None:
        if self.started_at is None:
            return None
        return self.started_at + CPF_REFUSALS_WINDOW

    def is_blocked(self, now: datetime) -> bool:
        """5 recusas na janela e menos de 24 horas desde a primeira."""

        ends_at = self._ends_at()
        return self.count >= CPF_REFUSALS_LIMIT and ends_at is not None and now < ends_at

    def retry_after_seconds(self, now: datetime) -> int:
        """Segundos ate o fim do bloqueio, arredondados para cima (`Retry-After`).

        Nunca menos de 1: so e chamado com a janela bloqueada.
        """

        ends_at = self._ends_at()
        if ends_at is None:
            return 1
        return max(1, math.ceil((ends_at - now).total_seconds()))

    def register_refusal(self, now: datetime) -> CpfRefusalWindow:
        """Conta mais uma recusa; janela vazia ou vencida comeca outra em `now`."""

        ends_at = self._ends_at()
        if ends_at is None or now >= ends_at:
            return CpfRefusalWindow(count=1, started_at=now)
        return CpfRefusalWindow(count=self.count + 1, started_at=self.started_at)
