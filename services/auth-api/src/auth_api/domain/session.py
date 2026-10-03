"""Entidade de dominio para sessao autenticada."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import Enum

# Politica temporal da sessao deslizante (TASK-AUTH-015, ADR-005). O dominio e a
# fonte destes valores; `auth_api.settings` os importa como default configuravel.
DEFAULT_SESSION_INACTIVITY_TIMEOUT_SECONDS = 1800
DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS = 43200


class SessionStatus(str, Enum):
    """Estados possiveis de uma sessao de usuario."""

    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"
    REVOKED = "REVOKED"
    COMPROMISED = "COMPROMISED"
    LOGGED_OUT = "LOGGED_OUT"


@dataclass(slots=True)
class Session:
    """Representa uma sessao de usuario controlada pelo backend.

    A sessao e deslizante (TASK-AUTH-015, ADR-005): cada requisicao autenticada
    bem-sucedida renova a janela de inatividade, e o teto absoluto, contado desde
    `started_at`, nunca e deslocado por atividade.
    """

    session_id: str
    user_id: str
    started_at: datetime
    expires_at: datetime
    last_activity_at: datetime
    created_at: datetime
    updated_at: datetime
    status: SessionStatus = SessionStatus.ACTIVE
    ended_at: datetime | None = None
    end_reason: str | None = None
    device_id: str | None = None
    inactivity_timeout_seconds: int = DEFAULT_SESSION_INACTIVITY_TIMEOUT_SECONDS
    absolute_timeout_seconds: int = DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS

    @classmethod
    def create(
        cls,
        *,
        session_id: str,
        user_id: str,
        started_at: datetime | None = None,
        inactivity_timeout_seconds: int = DEFAULT_SESSION_INACTIVITY_TIMEOUT_SECONDS,
        absolute_timeout_seconds: int = DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS,
        device_id: str | None = None,
    ) -> Session:
        """Cria uma sessao ativa com janela de inatividade e teto absoluto."""

        current_time = started_at or datetime.now(UTC)

        return cls(
            session_id=session_id,
            user_id=user_id,
            started_at=current_time,
            expires_at=current_time + timedelta(seconds=absolute_timeout_seconds),
            last_activity_at=current_time,
            created_at=current_time,
            updated_at=current_time,
            device_id=device_id,
            inactivity_timeout_seconds=inactivity_timeout_seconds,
            absolute_timeout_seconds=absolute_timeout_seconds,
        )

    @property
    def absolute_expires_at(self) -> datetime:
        """Instante do teto absoluto, sempre derivado de `started_at`.

        A coluna `expires_at` nao e usada como fonte desta decisao: registros
        anteriores a TASK-AUTH-015 a gravaram com a semantica da janela fixa, que
        podia ser deslocada pela confirmacao de atividade descontinuada.
        """

        return self.started_at + timedelta(seconds=self.absolute_timeout_seconds)

    @property
    def inactivity_expires_at(self) -> datetime:
        """Instante em que a sessao morre por inatividade, se nada mais ocorrer."""

        return self.last_activity_at + timedelta(seconds=self.inactivity_timeout_seconds)

    def is_active(self, current_time: datetime | None = None) -> bool:
        """Indica se a sessao ainda pode ser usada."""

        return self.status == SessionStatus.ACTIVE and not self.is_expired(current_time)

    def is_expired(self, current_time: datetime | None = None) -> bool:
        """Indica se a janela temporal da sessao terminou.

        Responde apenas sobre tempo (mais o status `EXPIRED`, que registra uma
        expiracao ja observada). Os encerramentos por decisao — `REVOKED`,
        `COMPROMISED` e `LOGGED_OUT` — nao sao expiracao e precisam ser
        distinguidos pelo `status`, nunca por este metodo.
        """

        now = current_time or datetime.now(UTC)

        return (
            self.status == SessionStatus.EXPIRED
            or now >= self.absolute_expires_at
            or now >= self.inactivity_expires_at
        )

    def update_last_activity(self, at: datetime | None = None) -> bool:
        """Avanca o instante de ultima atividade, que nunca retrocede.

        Retorna True somente quando o valor foi efetivamente avancado.
        """

        current_time = at or datetime.now(UTC)

        if current_time <= self.last_activity_at:
            return False

        self.last_activity_at = current_time
        self.updated_at = current_time

        return True

    def mark_expired(self, at: datetime | None = None) -> None:
        """Marca a sessao como expirada."""

        self._finish(SessionStatus.EXPIRED, at, "expired")

    def revoke(self, *, at: datetime | None = None, reason: str | None = None) -> None:
        """Revoga a sessao por decisao administrativa ou de seguranca."""

        self._finish(SessionStatus.REVOKED, at, reason or "revoked")

    def mark_compromised(self, *, at: datetime | None = None, reason: str | None = None) -> None:
        """Marca a sessao como comprometida."""

        self._finish(SessionStatus.COMPROMISED, at, reason or "compromised")

    def mark_logged_out(self, *, at: datetime | None = None, reason: str | None = None) -> None:
        """Marca a sessao como encerrada por logout."""

        self._finish(SessionStatus.LOGGED_OUT, at, reason or "logged_out")

    def _finish(self, status: SessionStatus, at: datetime | None, reason: str) -> None:
        current_time = at or datetime.now(UTC)
        self.status = status
        self.ended_at = current_time
        self.end_reason = reason
        self.updated_at = current_time
