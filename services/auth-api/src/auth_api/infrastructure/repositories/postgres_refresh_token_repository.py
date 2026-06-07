"""Repositorio PostgreSQL de refresh tokens persistidos por hash."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker

from auth_api.domain.refresh_token import RefreshToken, RefreshTokenStatus
from auth_api.infrastructure.database.models import RefreshTokenModel


class PostgresRefreshTokenRepository:
    """Persistencia SQLAlchemy sincrona para refresh tokens."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def save(self, refresh_token: RefreshToken) -> None:
        with self._session_factory.begin() as session:
            refresh_token_model = session.get(RefreshTokenModel, refresh_token.refresh_token_id)

            if refresh_token_model is None:
                session.add(RefreshTokenModel.create(refresh_token))
                return

            refresh_token_model.update_from_domain(refresh_token)

    def find_by_hash(self, token_hash: str) -> RefreshToken | None:
        if not token_hash:
            return None

        with self._session_factory() as session:
            refresh_token_model = session.scalar(
                select(RefreshTokenModel).where(RefreshTokenModel.token_hash == token_hash)
            )

            if refresh_token_model is None:
                return None

            return refresh_token_model.to_domain()

    def find_active_by_hash(self, token_hash: str) -> RefreshToken | None:
        refresh_token = self.find_by_hash(token_hash)

        if refresh_token is None or not refresh_token.is_active(datetime.now(UTC)):
            return None

        return refresh_token

    def mark_rotated(
        self,
        refresh_token_id: str,
        replaced_by_token_id: str,
        rotated_at: datetime,
    ) -> bool:
        with self._session_factory.begin() as session:
            refresh_token_model = session.get(RefreshTokenModel, refresh_token_id)

            if refresh_token_model is None:
                return False

            refresh_token_model.status = RefreshTokenStatus.ROTATED.value
            refresh_token_model.replaced_by_token_id = replaced_by_token_id
            refresh_token_model.revoked_at = rotated_at
            refresh_token_model.updated_at = rotated_at

            return True

    def mark_revoked(self, refresh_token_id: str, revoked_at: datetime, reason: str) -> bool:
        del reason

        with self._session_factory.begin() as session:
            refresh_token_model = session.get(RefreshTokenModel, refresh_token_id)

            if refresh_token_model is None:
                return False

            refresh_token_model.status = RefreshTokenStatus.REVOKED.value
            refresh_token_model.revoked_at = revoked_at
            refresh_token_model.updated_at = revoked_at

            return True

    def mark_reused(self, refresh_token_id: str, reused_at: datetime) -> bool:
        with self._session_factory.begin() as session:
            refresh_token_model = session.get(RefreshTokenModel, refresh_token_id)

            if refresh_token_model is None:
                return False

            refresh_token_model.status = RefreshTokenStatus.REUSED.value
            refresh_token_model.reuse_detected_at = reused_at
            refresh_token_model.updated_at = reused_at

            return True

    def find_active_by_session(self, session_id: str) -> list[RefreshToken]:
        if not session_id:
            return []

        now = datetime.now(UTC)

        with self._session_factory() as session:
            refresh_token_models = session.scalars(
                select(RefreshTokenModel).where(RefreshTokenModel.session_id == session_id)
            ).all()

            return [
                refresh_token
                for refresh_token in (
                    refresh_token_model.to_domain() for refresh_token_model in refresh_token_models
                )
                if refresh_token.is_active(now)
            ]

    def revoke_all_by_session(self, session_id: str, revoked_at: datetime, reason: str) -> int:
        del reason

        with self._session_factory.begin() as session:
            refresh_token_models = session.scalars(
                select(RefreshTokenModel).where(RefreshTokenModel.session_id == session_id)
            ).all()
            revoked_count = 0

            for refresh_token_model in refresh_token_models:
                if not refresh_token_model.to_domain().is_active(revoked_at):
                    continue

                refresh_token_model.status = RefreshTokenStatus.REVOKED.value
                refresh_token_model.revoked_at = revoked_at
                refresh_token_model.updated_at = revoked_at
                revoked_count += 1

            return revoked_count

    def revoke_active_by_user(self, user_id: str, revoked_at: datetime, reason: str) -> int:
        """Revoga via UPDATE direto os refresh tokens ativos e nao expirados de um usuario."""

        del reason

        with self._session_factory.begin() as session:
            result = session.execute(
                update(RefreshTokenModel)
                .where(
                    RefreshTokenModel.user_id == user_id,
                    RefreshTokenModel.status == RefreshTokenStatus.ACTIVE.value,
                    RefreshTokenModel.expires_at > revoked_at,
                )
                .values(
                    status=RefreshTokenStatus.REVOKED.value,
                    revoked_at=revoked_at,
                    updated_at=revoked_at,
                )
                .execution_options(synchronize_session=False)
            )

            return result.rowcount
