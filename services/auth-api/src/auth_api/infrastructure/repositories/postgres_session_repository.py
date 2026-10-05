"""Repositorio PostgreSQL de sessoes autenticadas."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import or_, update
from sqlalchemy.orm import Session as OrmSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy.sql.elements import ColumnElement

from auth_api.domain.session import (
    DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS,
    DEFAULT_SESSION_INACTIVITY_TIMEOUT_SECONDS,
    Session,
    SessionStatus,
)
from auth_api.infrastructure.database.models import SessionModel


class PostgresSessionRepository:
    """Persistencia SQLAlchemy sincrona para sessoes."""

    def __init__(
        self,
        session_factory: sessionmaker[OrmSession],
        *,
        inactivity_timeout_seconds: int = DEFAULT_SESSION_INACTIVITY_TIMEOUT_SECONDS,
        absolute_timeout_seconds: int = DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS,
    ) -> None:
        self._session_factory = session_factory
        self._inactivity_timeout_seconds = inactivity_timeout_seconds
        self._absolute_timeout_seconds = absolute_timeout_seconds

    @property
    def session_factory(self) -> sessionmaker[OrmSession]:
        """Fabrica de sessoes SQLAlchemy, compartilhada com a unidade de refresh."""

        return self._session_factory

    @property
    def inactivity_timeout_seconds(self) -> int:
        return self._inactivity_timeout_seconds

    @property
    def absolute_timeout_seconds(self) -> int:
        return self._absolute_timeout_seconds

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

            return self._to_domain(session_model)

    def get_active_by_id(self, session_id: str) -> Session | None:
        session = self.get_by_id(session_id)

        if session is None or not session.is_active(datetime.now(UTC)):
            return None

        return session

    def mark_expired_if_due(self, session_id: str, now: datetime) -> bool:
        """Expira a sessao com um UPDATE condicional, para que so uma chamada concorrente venca."""

        absolute_threshold = now - timedelta(seconds=self._absolute_timeout_seconds)
        inactivity_threshold = now - timedelta(seconds=self._inactivity_timeout_seconds)

        with self._session_factory.begin() as db_session:
            result = db_session.execute(
                update(SessionModel)
                .where(
                    SessionModel.session_id == session_id,
                    SessionModel.status == SessionStatus.ACTIVE.value,
                    or_(
                        SessionModel.started_at <= absolute_threshold,
                        SessionModel.last_activity_at <= inactivity_threshold,
                    ),
                )
                .values(
                    status=SessionStatus.EXPIRED.value,
                    ended_at=now,
                    end_reason="expired",
                    updated_at=now,
                )
                .execution_options(synchronize_session=False)
            )

            return result.rowcount == 1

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
        """Avanca `last_activity_at` com um UPDATE condicional, para nunca retroceder sob concorrencia."""

        with self._session_factory.begin() as db_session:
            result = db_session.execute(
                update(SessionModel)
                .where(
                    SessionModel.session_id == session_id,
                    SessionModel.status == SessionStatus.ACTIVE.value,
                    SessionModel.last_activity_at < at,
                )
                .values(last_activity_at=at, updated_at=at)
                .execution_options(synchronize_session=False)
            )

            return result.rowcount == 1

    def revoke_active_by_user(self, user_id: str, revoked_at: datetime, reason: str) -> int:
        """Revoga via UPDATE direto as sessoes ainda ativas de um usuario."""

        return self._revoke_active(
            SessionModel.user_id == user_id,
            revoked_at=revoked_at,
            reason=reason,
        )

    def revoke_active_by_device(self, device_id: str, revoked_at: datetime, reason: str) -> int:
        """Revoga via UPDATE direto as sessoes ainda ativas de um dispositivo."""

        return self._revoke_active(
            SessionModel.device_id == device_id,
            revoked_at=revoked_at,
            reason=reason,
        )

    def _revoke_active(
        self,
        scope: ColumnElement[bool],
        *,
        revoked_at: datetime,
        reason: str,
    ) -> int:
        """Revoga as sessoes do escopo ainda ativas, com a mesma regra temporal de `Session.is_active`."""

        absolute_threshold = revoked_at - timedelta(seconds=self._absolute_timeout_seconds)
        inactivity_threshold = revoked_at - timedelta(seconds=self._inactivity_timeout_seconds)

        with self._session_factory.begin() as db_session:
            result = db_session.execute(
                update(SessionModel)
                .where(
                    scope,
                    SessionModel.status == SessionStatus.ACTIVE.value,
                    SessionModel.started_at > absolute_threshold,
                    SessionModel.last_activity_at > inactivity_threshold,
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

    def _to_domain(self, session_model: SessionModel) -> Session:
        """Reconstroi a sessao aplicando a politica temporal configurada."""

        return session_model.to_domain(
            inactivity_timeout_seconds=self._inactivity_timeout_seconds,
            absolute_timeout_seconds=self._absolute_timeout_seconds,
        )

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
