"""Entidade de dominio para sessao autenticada."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import Enum

# Politica da sessao deslizante (TASK-AUTH-015, ADR-005); `settings` usa estes valores como default.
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
    """Sessao deslizante: o uso renova a inatividade, e o teto conta sempre de `started_at`."""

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
    # Sessao restrita: aberta com a senha temporaria e sem troca concluida (ADR-026,
    # RN-AUTH-38). Lida aqui, sem consulta a outro servico (TASK-AUTH-036).
    password_change_required: bool = False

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
        password_change_required: bool = False,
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
            password_change_required=password_change_required,
        )

    @property
    def absolute_expires_at(self) -> datetime:
        """Teto absoluto, derivado de `started_at`; o `expires_at` de registros antigos nao vale mais."""

        return self.started_at + timedelta(seconds=self.absolute_timeout_seconds)

    @property
    def inactivity_expires_at(self) -> datetime:
        """Instante em que a sessao morre por inatividade, se nada mais ocorrer."""

        return self.last_activity_at + timedelta(seconds=self.inactivity_timeout_seconds)

    def is_active(self, current_time: datetime | None = None) -> bool:
        """Indica se a sessao ainda pode ser usada."""

        return self.status == SessionStatus.ACTIVE and not self.is_expired(current_time)

    def is_expired(self, current_time: datetime | None = None) -> bool:
        """Indica se a janela de tempo terminou; revogacao, reuse e logout se veem pelo `status`."""

        now = current_time or datetime.now(UTC)

        return (
            self.status == SessionStatus.EXPIRED
            or now >= self.absolute_expires_at
            or now >= self.inactivity_expires_at
        )

    def update_last_activity(self, at: datetime | None = None) -> bool:
        """Avanca a ultima atividade, sem retroceder; retorna True so quando avanca."""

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
