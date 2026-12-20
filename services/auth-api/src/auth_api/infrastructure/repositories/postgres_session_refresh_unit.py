"""Unidade transacional PostgreSQL do refresh de sessao (TASK-AUTH-015)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session as OrmSession
from sqlalchemy.orm import sessionmaker

from auth_api.application.ports.session_refresh_unit import (
    RefreshArtifacts,
    RefreshTarget,
    SessionRefreshOutcome,
    SessionRefreshRequest,
    UserRevocationOutcome,
)
from auth_api.domain.refresh_token import RefreshTokenStatus
from auth_api.domain.session import Session, SessionStatus
from auth_api.infrastructure.database.models import RefreshTokenModel, SessionModel


class PostgresSessionRefreshUnit:
    """Refresh em uma transacao: um vencedor por token e nenhum estado parcial."""

    def __init__(
        self,
        session_factory: sessionmaker[OrmSession],
        *,
        clock: Callable[[], datetime],
        inactivity_timeout_seconds: int,
        absolute_timeout_seconds: int,
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock
        self._inactivity_timeout_seconds = inactivity_timeout_seconds
        self._absolute_timeout_seconds = absolute_timeout_seconds

    def refresh(self, request: SessionRefreshRequest) -> SessionRefreshOutcome:
        with self._session_factory.begin() as db_session:
            session_model = db_session.scalar(
                select(SessionModel)
                .where(SessionModel.session_id == request.session_id)
                .with_for_update(key_share=True)
            )
            # Lido depois do lock: quem esperou nao decide com um instante antigo.
            decision_now = self._clock()

            if session_model is None:
                return SessionRefreshOutcome("denied", decision_now, None)

            current_session = session_model.to_domain(
                inactivity_timeout_seconds=self._inactivity_timeout_seconds,
                absolute_timeout_seconds=self._absolute_timeout_seconds,
            )

            if current_session.status not in {SessionStatus.ACTIVE, SessionStatus.EXPIRED}:
                return SessionRefreshOutcome("denied", decision_now, current_session)

            session_ended_by_time = (
                current_session.status == SessionStatus.EXPIRED
                or current_session.is_expired(decision_now)
            )

            # Eleicao do vencedor: quem perde nao escreve nada nem chama a fabrica.
            if not self._rotate_refresh_token(db_session, request, decision_now):
                return SessionRefreshOutcome("conflict", decision_now, current_session)

            if not session_ended_by_time:
                target = RefreshTarget(
                    session_id=current_session.session_id,
                    user_id=request.user_id,
                    device_id=request.device_id,
                )
                artifacts = self._build_artifacts(request, target, decision_now)
                self._renew_activity(db_session, current_session.session_id, decision_now)
                current_session.update_last_activity(decision_now)
                self._insert_replacement(db_session, request.token_hash, artifacts, decision_now)

                return SessionRefreshOutcome(
                    "same_session",
                    decision_now,
                    current_session,
                    artifacts,
                )

            session_expired_now = False

            if current_session.status == SessionStatus.ACTIVE:
                session_expired_now = self._expire_session(
                    db_session,
                    current_session.session_id,
                    decision_now,
                )

            successor_session = Session.create(
                session_id=request.successor_session_id,
                user_id=request.user_id,
                started_at=decision_now,
                inactivity_timeout_seconds=self._inactivity_timeout_seconds,
                absolute_timeout_seconds=self._absolute_timeout_seconds,
                device_id=request.device_id,
                # A troca obrigatoria nao se perde quando a sessao vence (decisao de 2026-10-20).
                password_change_required=current_session.password_change_required,
            )
            # A sessao sucessora precisa existir antes do refresh token que a referencia.
            db_session.add(SessionModel.create(successor_session))
            db_session.flush()
            artifacts = self._build_artifacts(
                request,
                RefreshTarget(
                    session_id=successor_session.session_id,
                    user_id=request.user_id,
                    device_id=request.device_id,
                ),
                decision_now,
            )
            self._insert_replacement(db_session, request.token_hash, artifacts, decision_now)

            return SessionRefreshOutcome(
                "new_session",
                decision_now,
                successor_session,
                artifacts,
                session_expired_now=session_expired_now,
            )

    def revoke_user(self, user_id: str, reason: str) -> UserRevocationOutcome:
        """Revoga sessoes e refresh tokens do usuario em uma transacao (TASK-AUTH-031).

        Trava antes as sessoes do usuario, como o refresh trava a sua: uma renovacao em
        andamento termina primeiro e os UPDATEs abaixo alcancam o que ela criou; uma que
        chega depois encontra o refresh token ja revogado. A ordem fixa evita deadlock
        entre duas revogacoes do mesmo usuario.
        """

        with self._session_factory.begin() as db_session:
            db_session.execute(
                select(SessionModel.session_id)
                .where(SessionModel.user_id == user_id)
                .order_by(SessionModel.session_id)
                .with_for_update()
            ).all()
            # Lido depois do lock, pelo mesmo motivo do refresh.
            revoked_at = self._clock()
            sessions_revoked = self._revoke_active_sessions(db_session, user_id, revoked_at, reason)
            refresh_tokens_revoked = db_session.execute(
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
            ).rowcount

        return UserRevocationOutcome(revoked_at, sessions_revoked, refresh_tokens_revoked)

    def _revoke_active_sessions(
        self,
        db_session: OrmSession,
        user_id: str,
        revoked_at: datetime,
        reason: str,
    ) -> int:
        """Mesma regra temporal de `PostgresSessionRepository.revoke_active_by_user`."""

        absolute_threshold = revoked_at - timedelta(seconds=self._absolute_timeout_seconds)
        inactivity_threshold = revoked_at - timedelta(seconds=self._inactivity_timeout_seconds)

        return db_session.execute(
            update(SessionModel)
            .where(
                SessionModel.user_id == user_id,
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
        ).rowcount

    @staticmethod
    def _build_artifacts(
        request: SessionRefreshRequest,
        target: RefreshTarget,
        decision_now: datetime,
    ) -> RefreshArtifacts:
        """Chama a fabrica local e confere que o material usa o instante da decisao."""

        artifacts = request.artifacts_factory(target, decision_now)
        replacement = artifacts.replacement

        if (
            replacement.session_id != target.session_id
            or replacement.issued_at != decision_now
        ):
            raise ValueError("O material do refresh nao corresponde a sessao e ao instante da decisao.")

        return artifacts

    @staticmethod
    def _rotate_refresh_token(
        db_session: OrmSession,
        request: SessionRefreshRequest,
        decision_now: datetime,
    ) -> bool:
        """Marca o token como ROTATED; o ponteiro para o sucessor e gravado depois, por causa da FK."""

        result = db_session.execute(
            update(RefreshTokenModel)
            .where(
                RefreshTokenModel.token_hash == request.token_hash,
                RefreshTokenModel.session_id == request.session_id,
                RefreshTokenModel.status == RefreshTokenStatus.ACTIVE.value,
                RefreshTokenModel.expires_at > decision_now,
            )
            .values(
                status=RefreshTokenStatus.ROTATED.value,
                revoked_at=decision_now,
                updated_at=decision_now,
            )
            # Sem sincronizar em Python: o SQLite devolve datetime sem fuso e a comparacao falharia.
            .execution_options(synchronize_session=False)
        )

        return result.rowcount == 1

    @staticmethod
    def _renew_activity(db_session: OrmSession, session_id: str, decision_now: datetime) -> None:
        """Avanca `last_activity_at` sem retroceder. `updated_at` so muda quando avanca."""

        db_session.execute(
            update(SessionModel)
            .where(
                SessionModel.session_id == session_id,
                SessionModel.status == SessionStatus.ACTIVE.value,
                SessionModel.last_activity_at < decision_now,
            )
            .values(last_activity_at=decision_now, updated_at=decision_now)
            .execution_options(synchronize_session=False)
        )

    @staticmethod
    def _expire_session(db_session: OrmSession, session_id: str, decision_now: datetime) -> bool:
        result = db_session.execute(
            update(SessionModel)
            .where(
                SessionModel.session_id == session_id,
                SessionModel.status == SessionStatus.ACTIVE.value,
            )
            .values(
                status=SessionStatus.EXPIRED.value,
                ended_at=decision_now,
                end_reason="expired",
                updated_at=decision_now,
            )
            .execution_options(synchronize_session=False)
        )

        return result.rowcount == 1

    @staticmethod
    def _insert_replacement(
        db_session: OrmSession,
        token_hash: str,
        artifacts: RefreshArtifacts,
        decision_now: datetime,
    ) -> None:
        """Insere o sucessor antes de ligar `replaced_by_token_id`; o flush e explicito por causa da FK."""

        replacement = artifacts.replacement
        db_session.add(RefreshTokenModel.create(replacement))
        db_session.flush()
        db_session.execute(
            update(RefreshTokenModel)
            .where(RefreshTokenModel.token_hash == token_hash)
            .values(
                replaced_by_token_id=replacement.refresh_token_id,
                updated_at=decision_now,
            )
            .execution_options(synchronize_session=False)
        )
