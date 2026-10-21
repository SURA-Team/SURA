"""Unidade transacional PostgreSQL da troca de senha (TASK-AUTH-039 e TASK-AUTH-032)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session as OrmSession
from sqlalchemy.orm import sessionmaker

from auth_api.application.ports.password_change_unit import (
    PasswordChange,
    PasswordChangeOutcome,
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


class PostgresPasswordChangeUnit:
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

    def complete(self, change: PasswordChange) -> PasswordChangeOutcome:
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

            if user is None or not self._still_valid(db_session, user, change):
                return PasswordChangeOutcome(False, changed_at)

            self._save_password(db_session, change, changed_at)

            sessions_revoked, refresh_tokens_revoked = 0, 0

            # Na sessao comum, por enquanto, as demais sessoes nao mudam: o efeito sobre elas e
            # da TASK-AUTH-032 (decisao de Eduardo Kipper de 2026-10-21).
            if change.first_access:
                self._invalidate_temporary_password(db_session, change, changed_at)
                self._release_current_session(db_session, change, changed_at)
                sessions_revoked, refresh_tokens_revoked = self._revoke_other_sessions(
                    db_session, change, changed_at
                )

        return PasswordChangeOutcome(
            True, changed_at, sessions_revoked, refresh_tokens_revoked
        )

    @staticmethod
    def _still_valid(db_session: OrmSession, user: UserModel, change: PasswordChange) -> bool:
        """A senha conferida ainda vale, e a sessao continua ativa e do mesmo tipo.

        No primeiro acesso, a senha temporaria validada nao foi reemitida nem cancelada; na
        sessao comum, a senha definitiva nao foi trocada por outra requisicao.
        """

        session = db_session.scalar(
            select(SessionModel.session_id).where(
                SessionModel.session_id == change.session_id,
                SessionModel.user_id == change.user_id,
                SessionModel.status == SessionStatus.ACTIVE.value,
                SessionModel.password_change_required.is_(change.first_access),
            )
        )

        if session is None:
            return False

        if not change.first_access:
            return user.password_hash is not None and user.password_hash == change.current_password_hash

        temporary_password = db_session.scalar(
            select(TemporaryPasswordModel.temporary_password_id).where(
                TemporaryPasswordModel.temporary_password_id == change.temporary_password_id,
                TemporaryPasswordModel.user_id == change.user_id,
                TemporaryPasswordModel.invalidated_at.is_(None),
            )
        )

        return temporary_password is not None

    @staticmethod
    def _save_password(
        db_session: OrmSession, change: PasswordChange, changed_at: datetime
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
        db_session: OrmSession, change: PasswordChange, changed_at: datetime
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
        db_session: OrmSession, change: PasswordChange, changed_at: datetime
    ) -> None:
        db_session.execute(
            update(SessionModel)
            .where(SessionModel.session_id == change.session_id)
            .values(password_change_required=False, updated_at=changed_at)
            .execution_options(synchronize_session=False)
        )

    @staticmethod
    def _revoke_other_sessions(
        db_session: OrmSession, change: PasswordChange, changed_at: datetime
    ) -> tuple[int, int]:
        """Revoga as demais sessoes e os refresh tokens delas; no primeiro acesso, so as restritas.

        Os refresh tokens sao revogados tambem nas sessoes ja vencidas, porque o refresh
        cria a sucessora de uma sessao vencida (ADR-005, TASK-AUTH-036).
        """

        other_sessions = [
            SessionModel.user_id == change.user_id,
            SessionModel.session_id != change.session_id,
        ]

        if change.first_access:
            other_sessions.append(SessionModel.password_change_required.is_(True))

        refresh_tokens_revoked = db_session.execute(
            update(RefreshTokenModel)
            .where(
                RefreshTokenModel.user_id == change.user_id,
                RefreshTokenModel.status == RefreshTokenStatus.ACTIVE.value,
                RefreshTokenModel.session_id.in_(
                    select(SessionModel.session_id).where(*other_sessions)
                ),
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
            .where(*other_sessions, SessionModel.status == SessionStatus.ACTIVE.value)
            .values(
                status=SessionStatus.REVOKED.value,
                ended_at=changed_at,
                end_reason=PASSWORD_CHANGED_REASON,
                updated_at=changed_at,
            )
            .execution_options(synchronize_session=False)
        ).rowcount

        return sessions_revoked, refresh_tokens_revoked
