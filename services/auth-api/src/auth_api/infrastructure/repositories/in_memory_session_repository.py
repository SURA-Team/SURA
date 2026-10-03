"""Repositorio in-memory de sessoes."""

from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime
from threading import RLock

from auth_api.domain.session import (
    DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS,
    DEFAULT_SESSION_INACTIVITY_TIMEOUT_SECONDS,
    Session,
    SessionStatus,
)


class InMemorySessionRepository:
    """Persistencia em memoria de sessoes para desenvolvimento e testes."""

    def __init__(
        self,
        *,
        inactivity_timeout_seconds: int = DEFAULT_SESSION_INACTIVITY_TIMEOUT_SECONDS,
        absolute_timeout_seconds: int = DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS,
    ) -> None:
        self._inactivity_timeout_seconds = inactivity_timeout_seconds
        self._absolute_timeout_seconds = absolute_timeout_seconds
        self._sessions_by_id: dict[str, Session] = {}
        self._lock = RLock()

    @property
    def lock(self) -> RLock:
        """Lock que protege este repositorio."""

        return self._lock

    def snapshot_state(self) -> dict[str, Session]:
        """Copia o estado, para o rollback local da unidade de refresh."""

        with self._lock:
            return {key: deepcopy(value) for key, value in self._sessions_by_id.items()}

    def restore_state(self, state: dict[str, Session]) -> None:
        """Restaura o estado copiado por `snapshot_state`."""

        with self._lock:
            self._sessions_by_id = state

    def save(self, session: Session) -> None:
        """Salva ou substitui uma sessao por id.

        A politica temporal e sempre a do repositorio, e nao a do objeto recebido:
        no Postgres ela tambem nao e persistida, vem da configuracao.
        """

        with self._lock:
            stored_session = deepcopy(session)
            stored_session.inactivity_timeout_seconds = self._inactivity_timeout_seconds
            stored_session.absolute_timeout_seconds = self._absolute_timeout_seconds
            self._sessions_by_id[session.session_id] = stored_session

    def get_by_id(self, session_id: str) -> Session | None:
        """Busca uma sessao pelo identificador."""

        with self._lock:
            session = self._sessions_by_id.get(session_id)

            return deepcopy(session) if session is not None else None

    def get_active_by_id(self, session_id: str) -> Session | None:
        """Busca uma sessao ativa e ainda nao expirada."""

        with self._lock:
            session = self._sessions_by_id.get(session_id)

            if session is None or not session.is_active(datetime.now(UTC)):
                return None

            return deepcopy(session)

    def mark_expired_if_due(self, session_id: str, now: datetime) -> bool:
        """Expira a sessao somente se ela ainda estiver ACTIVE e vencida em `now`.

        A verificacao e a escrita acontecem sob o mesmo lock, entao duas chamadas
        concorrentes sobre a mesma sessao vencida nao podem ganhar as duas.
        """

        with self._lock:
            session = self._sessions_by_id.get(session_id)

            if (
                session is None
                or session.status != SessionStatus.ACTIVE
                or not session.is_expired(now)
            ):
                return False

            session.mark_expired(now)

            return True

    def revoke(self, session_id: str, reason: str) -> bool:
        """Revoga uma sessao."""

        with self._lock:
            session = self._sessions_by_id.get(session_id)

            if session is None:
                return False

            session.revoke(reason=reason)

            return True

    def revoke_active_by_user(self, user_id: str, revoked_at: datetime, reason: str) -> int:
        """Revoga todas as sessoes ativas de um usuario."""

        with self._lock:
            revoked_count = 0

            for session in self._sessions_by_id.values():
                if session.user_id != user_id or not session.is_active(revoked_at):
                    continue

                session.revoke(at=revoked_at, reason=reason)
                revoked_count += 1

            return revoked_count

    def revoke_active_by_device(self, device_id: str, revoked_at: datetime, reason: str) -> int:
        """Revoga todas as sessoes ativas de um dispositivo."""

        with self._lock:
            revoked_count = 0

            for session in self._sessions_by_id.values():
                if session.device_id != device_id or not session.is_active(revoked_at):
                    continue

                session.revoke(at=revoked_at, reason=reason)
                revoked_count += 1

            return revoked_count

    def mark_logged_out(self, session_id: str, reason: str) -> bool:
        """Marca uma sessao como encerrada por logout voluntario."""

        with self._lock:
            session = self._sessions_by_id.get(session_id)

            if session is None:
                return False

            session.mark_logged_out(reason=reason)

            return True

    def mark_compromised(self, session_id: str, reason: str) -> bool:
        """Marca uma sessao como comprometida."""

        with self._lock:
            session = self._sessions_by_id.get(session_id)

            if session is None:
                return False

            session.mark_compromised(reason=reason)

            return True

    def update_last_activity(self, session_id: str, at: datetime) -> bool:
        """Avanca o ultimo instante de atividade de uma sessao ativa (TASK-AUTH-015).

        Retorna True somente quando o valor avanca. Sessao inexistente, sessao que
        nao esteja `ACTIVE` e instante igual ou anterior ao gravado retornam False.
        """

        with self._lock:
            session = self._sessions_by_id.get(session_id)

            if session is None or session.status != SessionStatus.ACTIVE:
                return False

            return session.update_last_activity(at)
