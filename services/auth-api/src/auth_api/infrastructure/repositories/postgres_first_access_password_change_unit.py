"""Unidade transacional PostgreSQL da troca de senha no primeiro acesso (TASK-AUTH-039)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session as OrmSession
from sqlalchemy.orm import sessionmaker

from auth_api.application.ports.first_access_password_change_unit import (
    FirstAccessPasswordChange,
    FirstAccessPasswordChangeOutcome,
)
from auth_api.domain.refresh_token import RefreshTokenStatus
from auth_api.domain.session import SessionStatus
from auth_api.domain.temporary_password import PASSWORD_CHANGED_REASON
from auth_api.infrastructure.database.models import (
    RefreshTokenModel,
    SessionModel,
    TemporaryPasswordModel,
    UserModel,
)


class PostgresFirstAccessPasswordChangeUnit:
    """Credencial, senha temporaria, sessoes e refresh tokens numa so transacao.

    Usa o sessionmaker das sessoes e dos refresh tokens; as quatro tabelas estao no mesmo
    banco. Uma excecao em qualquer passo desfaz todos.
    """

    def __init__(
        self,
        session_factory: sessionmaker[OrmSession],
        *,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock or (lambda: datetime.now(UTC))

    def complete(self, change: FirstAccessPasswordChange) -> FirstAccessPasswordChangeOutcome:
        with self._session_factory.begin() as db_session:
            # Mesma linha que serializa a emissao e o cancelamento da senha temporaria. O
            # NO KEY UPDATE nao bloqueia a FK da sessao sucessora de um refresh em andamento.
            user = db_session.get(UserModel, change.user_id, with_for_update={"key_share": True})
            # Sessoes do usuario na mesma ordem da revogacao por usuario, sem deadlock.
            db_session.execute(
                select(SessionModel.session_id)
                .where(SessionModel.user_id == change.user_id)
                .order_by(SessionModel.session_id)
                .with_for_update(key_share=True)
            ).all()
            # Lido depois das travas, como no refresh.
            changed_at = self._clock()

            if user is None or not self._still_valid(db_session, change):
                return FirstAccessPasswordChangeOutcome(False, changed_at)

            self._save_password(db_session, change, changed_at)
            self._invalidate_temporary_password(db_session, change, changed_at)
            self._release_current_session(db_session, change, changed_at)
            sessions_revoked, refresh_tokens_revoked = self._revoke_other_restricted_sessions(
                db_session, change, changed_at
            )

        return FirstAccessPasswordChangeOutcome(
            True, changed_at, sessions_revoked, refresh_tokens_revoked
        )

    @staticmethod
    def _still_valid(db_session: OrmSession, change: FirstAccessPasswordChange) -> bool:
        """A senha temporaria validada ainda vale, e a sessao ainda esta ativa e restrita."""

        temporary_password = db_session.scalar(
            select(TemporaryPasswordModel.temporary_password_id).where(
                TemporaryPasswordModel.temporary_password_id == change.temporary_password_id,
                TemporaryPasswordModel.user_id == change.user_id,
                TemporaryPasswordModel.invalidated_at.is_(None),
            )
        )
        session = db_session.scalar(
            select(SessionModel.session_id).where(
                SessionModel.session_id == change.session_id,
                SessionModel.user_id == change.user_id,
                SessionModel.status == SessionStatus.ACTIVE.value,
                SessionModel.password_change_required.is_(True),
            )
        )

        return temporary_password is not None and session is not None

    @staticmethod
    def _save_password(
        db_session: OrmSession, change: FirstAccessPasswordChange, changed_at: datetime
    ) -> None:
        """Vale tambem para o convidado, cujo `password_hash` ainda e nulo (TASK-AUTH-037)."""

        db_session.execute(
            update(UserModel)
            .where(UserModel.id == change.user_id)
            .values(password_hash=change.new_password_hash, updated_at=changed_at)
            .execution_options(synchronize_session=False)
        )

    @staticmethod
    def _invalidate_temporary_password(
        db_session: OrmSession, change: FirstAccessPasswordChange, changed_at: datetime
    ) -> None:
        db_session.execute(
            update(TemporaryPasswordModel)
            .where(
                TemporaryPasswordModel.user_id == change.user_id,
                TemporaryPasswordModel.invalidated_at.is_(None),
            )
            .values(invalidated_at=changed_at, invalidation_reason=PASSWORD_CHANGED_REASON)
            .execution_options(synchronize_session=False)
        )

    @staticmethod
    def _release_current_session(
        db_session: OrmSession, change: FirstAccessPasswordChange, changed_at: datetime
    ) -> None:
        db_session.execute(
            update(SessionModel)
            .where(SessionModel.session_id == change.session_id)
            .values(password_change_required=False, updated_at=changed_at)
            .execution_options(synchronize_session=False)
        )

    @staticmethod
    def _revoke_other_restricted_sessions(
        db_session: OrmSession, change: FirstAccessPasswordChange, changed_at: datetime
    ) -> tuple[int, int]:
        """Revoga as demais sessoes abertas com a senha temporaria e os refresh tokens delas.

        Os refresh tokens sao revogados tambem nas sessoes ja vencidas, porque o refresh
        cria a sucessora de uma sessao vencida, e ela herdaria a restricao (TASK-AUTH-036).
        """

        other_restricted = select(SessionModel.session_id).where(
            SessionModel.user_id == change.user_id,
            SessionModel.session_id != change.session_id,
            SessionModel.password_change_required.is_(True),
        )
        refresh_tokens_revoked = db_session.execute(
            update(RefreshTokenModel)
            .where(
                RefreshTokenModel.user_id == change.user_id,
                RefreshTokenModel.status == RefreshTokenStatus.ACTIVE.value,
                RefreshTokenModel.session_id.in_(other_restricted),
            )
            .values(
                status=RefreshTokenStatus.REVOKED.value,
                revoked_at=changed_at,
                updated_at=changed_at,
            )
            .execution_options(synchronize_session=False)
        ).rowcount
        sessions_revoked = db_session.execute(
            update(SessionModel)
            .where(
                SessionModel.user_id == change.user_id,
                SessionModel.session_id != change.session_id,
                SessionModel.password_change_required.is_(True),
                SessionModel.status == SessionStatus.ACTIVE.value,
            )
            .values(
                status=SessionStatus.REVOKED.value,
                ended_at=changed_at,
                end_reason=PASSWORD_CHANGED_REASON,
                updated_at=changed_at,
            )
            .execution_options(synchronize_session=False)
        ).rowcount

        return sessions_revoked, refresh_tokens_revoked
