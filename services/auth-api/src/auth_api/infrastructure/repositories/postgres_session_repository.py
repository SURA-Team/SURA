"""Repositorio PostgreSQL de sessoes autenticadas."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import update
from sqlalchemy.orm import Session as OrmSession
from sqlalchemy.orm import sessionmaker

from auth_api.domain.session import Session, SessionStatus
from auth_api.infrastructure.database.models import SessionModel
from auth_api.settings import DEFAULT_SESSION_ACTIVITY_PROMPT_AFTER_SECONDS


class PostgresSessionRepository:
    """Persistencia SQLAlchemy sincrona para sessoes."""

    def __init__(
        self,
        session_factory: sessionmaker[OrmSession],
        *,
        activity_prompt_after_seconds: int = DEFAULT_SESSION_ACTIVITY_PROMPT_AFTER_SECONDS,
    ) -> None:
        self._session_factory = session_factory
        self._activity_prompt_after_seconds = activity_prompt_after_seconds

    def save(self, session: Session) -> None:
        with self._session_factory.begin() as db_session:
            session_model = db_session.get(SessionModel, session.session_id)

            if session_model is None:
                db_session.add(SessionModel.create(session))
                return

            session_model.update_from_domain(session)

    def get_by_id(self, session_id: str) -> Session | None:
        with self._session_factory() as db_session:
            session_model = db_session.get(SessionModel, session_id)

            if session_model is None:
                return None

            return session_model.to_domain()

    def get_active_by_id(self, session_id: str) -> Session | None:
        session = self.get_by_id(session_id)

        if session is None or not session.is_active(datetime.now(UTC)):
            return None

        return session

    def mark_expired(self, session_id: str) -> bool:
        return self._finish_session(
            session_id,
            SessionStatus.EXPIRED,
            reason="expired",
            ended_at=datetime.now(UTC),
        )

    def extend_session(
        self,
        session_id: str,
        new_expires_at: datetime,
        confirmed_at: datetime,
    ) -> bool:
        with self._session_factory.begin() as db_session:
            session_model = db_session.get(SessionModel, session_id)

            if session_model is None or not session_model.to_domain().is_active(confirmed_at):
                return False

            session_model.expires_at = new_expires_at
            session_model.confirmed_at = confirmed_at
            session_model.last_activity_at = confirmed_at
            session_model.activity_confirmation_required_at = confirmed_at + timedelta(
                seconds=self._activity_prompt_after_seconds
            )
            session_model.updated_at = confirmed_at

            return True

    def revoke(self, session_id: str, reason: str) -> bool:
        return self._finish_session(
            session_id,
            SessionStatus.REVOKED,
            reason=reason,
            ended_at=datetime.now(UTC),
        )

    def mark_logged_out(self, session_id: str, reason: str) -> bool:
        return self._finish_session(
            session_id,
            SessionStatus.LOGGED_OUT,
            reason=reason,
            ended_at=datetime.now(UTC),
        )

    def mark_compromised(self, session_id: str, reason: str) -> bool:
        return self._finish_session(
            session_id,
            SessionStatus.COMPROMISED,
            reason=reason,
            ended_at=datetime.now(UTC),
        )

    def update_last_activity(self, session_id: str, at: datetime) -> bool:
        with self._session_factory.begin() as db_session:
            session_model = db_session.get(SessionModel, session_id)

            if session_model is None:
                return False

            session_model.last_activity_at = at
            session_model.updated_at = at

            return True

    def revoke_active_by_user(self, user_id: str, revoked_at: datetime, reason: str) -> int:
        """Revoga via UPDATE direto as sessoes ativas e nao expiradas de um usuario."""

        with self._session_factory.begin() as db_session:
            result = db_session.execute(
                update(SessionModel)
                .where(
                    SessionModel.user_id == user_id,
                    SessionModel.status == SessionStatus.ACTIVE.value,
                    SessionModel.expires_at > revoked_at,
                )
                .values(
                    status=SessionStatus.REVOKED.value,
                    ended_at=revoked_at,
                    end_reason=reason,
                    updated_at=revoked_at,
                )
                .execution_options(synchronize_session=False)
            )

            return result.rowcount

    def revoke_active_by_device(self, device_id: str, revoked_at: datetime, reason: str) -> int:
        """Revoga via UPDATE direto as sessoes ativas e nao expiradas de um dispositivo."""

        with self._session_factory.begin() as db_session:
            result = db_session.execute(
                update(SessionModel)
                .where(
                    SessionModel.device_id == device_id,
                    SessionModel.status == SessionStatus.ACTIVE.value,
                    SessionModel.expires_at > revoked_at,
                )
                .values(
                    status=SessionStatus.REVOKED.value,
                    ended_at=revoked_at,
                    end_reason=reason,
                    updated_at=revoked_at,
                )
                .execution_options(synchronize_session=False)
            )

            return result.rowcount

    def _finish_session(
        self,
        session_id: str,
        status: SessionStatus,
        *,
        reason: str,
        ended_at: datetime,
    ) -> bool:
        with self._session_factory.begin() as db_session:
            session_model = db_session.get(SessionModel, session_id)

            if session_model is None:
                return False

            session_model.status = status.value
            session_model.ended_at = ended_at
            session_model.end_reason = reason
            session_model.updated_at = ended_at

            return True
