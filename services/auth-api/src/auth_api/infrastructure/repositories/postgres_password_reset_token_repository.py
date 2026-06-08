"""Repositorio PostgreSQL de tokens de reset de senha persistidos por hash."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from auth_api.domain.password_reset_token import (
    FINAL_STATUSES,
    PasswordResetToken,
    PasswordResetTokenStatus,
)
from auth_api.infrastructure.database.models import PasswordResetTokenModel

_FINAL_STATUS_VALUES: frozenset[str] = frozenset(s.value for s in FINAL_STATUSES)


class PostgresPasswordResetTokenRepository:
    """Persistencia SQLAlchemy sincrona para reset tokens."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def save(self, reset_token: PasswordResetToken) -> None:
        with self._session_factory.begin() as session:
            reset_token_model = session.get(
                PasswordResetTokenModel,
                reset_token.reset_token_id,
            )

            if reset_token_model is None:
                session.add(PasswordResetTokenModel.create(reset_token))
                return

            reset_token_model.update_from_domain(reset_token)

    def find_by_hash(self, token_hash: str) -> PasswordResetToken | None:
        if not token_hash:
            return None

        with self._session_factory() as session:
            reset_token_model = session.scalar(
                select(PasswordResetTokenModel).where(
                    PasswordResetTokenModel.token_hash == token_hash
                )
            )

            if reset_token_model is None:
                return None

            return reset_token_model.to_domain()

    def find_active_by_hash(self, token_hash: str) -> PasswordResetToken | None:
        reset_token = self.find_by_hash(token_hash)

        if reset_token is None or not reset_token.is_active(datetime.now(UTC)):
            return None

        return reset_token

    def consume_active_by_hash(self, token_hash: str, used_at: datetime) -> PasswordResetToken | None:
        """Consome atomicamente um token ativo marcando-o como USED."""

        if not token_hash:
            return None

        with self._session_factory.begin() as session:
            reset_token_model = session.scalar(
                select(PasswordResetTokenModel).where(
                    PasswordResetTokenModel.token_hash == token_hash
                )
            )

            if reset_token_model is None:
                return None

            domain = reset_token_model.to_domain()

            if not domain.is_active(used_at):
                return None

            reset_token_model.status = PasswordResetTokenStatus.USED.value
            reset_token_model.used_at = used_at
            reset_token_model.updated_at = used_at

            return reset_token_model.to_domain()

    def find_active_by_user(self, user_id: str) -> list[PasswordResetToken]:
        if not user_id:
            return []

        now = datetime.now(UTC)

        with self._session_factory() as session:
            reset_token_models = session.scalars(
                select(PasswordResetTokenModel).where(
                    PasswordResetTokenModel.user_id == user_id
                )
            ).all()

            return [
                reset_token
                for reset_token in (
                    reset_token_model.to_domain() for reset_token_model in reset_token_models
                )
                if reset_token.is_active(now)
            ]

    def mark_used(self, reset_token_id: str, used_at: datetime) -> bool:
        with self._session_factory.begin() as session:
            reset_token_model = session.get(PasswordResetTokenModel, reset_token_id)

            if reset_token_model is None:
                return False

            if reset_token_model.status in _FINAL_STATUS_VALUES:
                return False

            reset_token_model.status = PasswordResetTokenStatus.USED.value
            reset_token_model.used_at = used_at
            reset_token_model.updated_at = used_at

            return True

    def mark_expired(self, reset_token_id: str, expired_at: datetime) -> bool:
        with self._session_factory.begin() as session:
            reset_token_model = session.get(PasswordResetTokenModel, reset_token_id)

            if reset_token_model is None:
                return False

            if reset_token_model.status in _FINAL_STATUS_VALUES:
                return False

            reset_token_model.status = PasswordResetTokenStatus.EXPIRED.value
            reset_token_model.updated_at = expired_at

            return True

    def mark_revoked(self, reset_token_id: str, revoked_at: datetime, reason: str) -> bool:
        with self._session_factory.begin() as session:
            reset_token_model = session.get(PasswordResetTokenModel, reset_token_id)

            if reset_token_model is None:
                return False

            if reset_token_model.status in _FINAL_STATUS_VALUES:
                return False

            reset_token_model.status = PasswordResetTokenStatus.REVOKED.value
            reset_token_model.revoked_at = revoked_at
            reset_token_model.revoked_reason = reason
            reset_token_model.updated_at = revoked_at

            return True

    def revoke_active_by_user(self, user_id: str, revoked_at: datetime, reason: str) -> int:
        if not user_id:
            return 0

        with self._session_factory.begin() as session:
            reset_token_models = session.scalars(
                select(PasswordResetTokenModel).where(
                    PasswordResetTokenModel.user_id == user_id
                )
            ).all()
            revoked_count = 0

            for reset_token_model in reset_token_models:
                if not reset_token_model.to_domain().is_active(revoked_at):
                    continue

                reset_token_model.status = PasswordResetTokenStatus.REVOKED.value
                reset_token_model.revoked_at = revoked_at
                reset_token_model.revoked_reason = reason
                reset_token_model.updated_at = revoked_at
                revoked_count += 1

            return revoked_count

    def increment_attempt_count(self, reset_token_id: str, attempted_at: datetime) -> bool:
        with self._session_factory.begin() as session:
            reset_token_model = session.get(PasswordResetTokenModel, reset_token_id)

            if reset_token_model is None:
                return False

            reset_token_model.attempt_count += 1
            reset_token_model.updated_at = attempted_at

            return True
