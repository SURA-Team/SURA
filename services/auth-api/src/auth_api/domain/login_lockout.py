"""Resultados da politica de bloqueio do login por tentativas invalidas (SPEC-003, ADR-041).

As chaves e as transicoes estao no data-model.md da SPEC-003. A identidade e sempre a
impressao digital do e-mail (`email_fingerprint`), nunca o e-mail.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

# A marca de desbloqueio a auditar dura 24 horas (R6 da pesquisa da SPEC-003).
LOGIN_UNLOCK_AUDIT_MARK_TTL_SECONDS = 86_400


class LoginReservationStatus(str, Enum):
    """Resposta da reserva de uma tentativa de login, feita antes da credencial (R2)."""

    ALLOWED = "allowed"
    # Bloqueio gravado: a tentativa e recusada com os segundos que faltam.
    BLOCKED = "blocked"
    # Contagem ja no limite, sem bloqueio gravado: recusada sem mudar o estado.
    EXCEEDED = "exceeded"


@dataclass(frozen=True, slots=True)
class PendingUnlockAudit:
    """Bloqueio ja terminado cujo `loginUnblocked(expired)` ainda nao foi gravado (R6)."""

    user_id: str | None
    blocked_until: datetime


@dataclass(frozen=True, slots=True)
class LoginReservation:
    status: LoginReservationStatus
    # So quando a tentativa e recusada: o valor do `Retry-After` (R4).
    retry_after_seconds: int | None = None
    pending_unlock: PendingUnlockAudit | None = None

    @property
    def allowed(self) -> bool:
        return self.status is LoginReservationStatus.ALLOWED


@dataclass(frozen=True, slots=True)
class LoginFailureResult:
    """Resultado de uma falha de credencial: se ela bloqueou, e ate quando."""

    blocked: bool
    blocked_until: datetime | None = None
