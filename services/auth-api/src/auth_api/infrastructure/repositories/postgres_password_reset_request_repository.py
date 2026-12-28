"""Repositorio PostgreSQL das solicitacoes de recuperacao de senha (TASK-AUTH-027)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from auth_api.application.ports.password_reset_request_repository import (
    CodeVerification,
    ResetTokenConsumption,
)
from auth_api.domain.password_reset_request import (
    PasswordResetRequest,
    ResetTokenOutcome,
    supersede_previous,
    verify_latest_code,
)
from auth_api.infrastructure.database.models import PasswordResetRequestModel


class PostgresPasswordResetRequestRepository:
    """Persistencia SQLAlchemy sincrona. As linhas do usuario ficam travadas
    (`FOR UPDATE`) durante cada decisao, para que tentativas concorrentes do codigo
    e usos concorrentes do `resetToken` nao passem do limite. Pedidos simultaneos nao
    precisam de trava: cada um so revoga os anteriores a ele."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def add(self, reset_request: PasswordResetRequest) -> None:
        with self._session_factory.begin() as session:
            session.add(PasswordResetRequestModel.create(reset_request))

    def revoke_previous(
        self,
        reset_request: PasswordResetRequest,
        *,
        revoked_at: datetime,
        reason: str,
    ) -> int:
        with self._session_factory.begin() as session:
            models_by_id = {
                model.request_id: model
                for model in _lock_user_requests(session, reset_request.user_id)
            }
            superseded = supersede_previous(
                [model.to_domain() for model in models_by_id.values()],
                reset_request,
                revoked_at=revoked_at,
                reason=reason,
            )

            for request in superseded:
                models_by_id[request.request_id].update_from_domain(request)

            return len(superseded)

    def find_by_reset_token(self, reset_token_hash: str) -> PasswordResetRequest | None:
        if not reset_token_hash:
            return None

        with self._session_factory() as session:
            model = session.scalar(
                select(PasswordResetRequestModel).where(
                    PasswordResetRequestModel.reset_token_hash == reset_token_hash
                )
            )

            return model.to_domain() if model is not None else None

    def verify_code(
        self,
        user_id: str,
        code_hash: str,
        *,
        current_time: datetime,
        reset_token_hash: str,
        reset_token_ttl_seconds: int,
    ) -> CodeVerification:
        with self._session_factory.begin() as session:
            models_by_id = {
                model.request_id: model for model in _lock_user_requests(session, user_id)
            }
            outcome, request = verify_latest_code(
                [model.to_domain() for model in models_by_id.values()],
                code_hash,
                current_time=current_time,
                reset_token_hash=reset_token_hash,
                reset_token_ttl_seconds=reset_token_ttl_seconds,
            )

            if request is not None:
                models_by_id[request.request_id].update_from_domain(request)

            return CodeVerification(outcome, request)

    def consume_reset_token(
        self,
        reset_token_hash: str,
        *,
        current_time: datetime,
    ) -> ResetTokenConsumption:
        if not reset_token_hash:
            return ResetTokenConsumption(ResetTokenOutcome.INVALID)

        with self._session_factory.begin() as session:
            model = session.scalar(
                select(PasswordResetRequestModel)
                .where(PasswordResetRequestModel.reset_token_hash == reset_token_hash)
                .with_for_update()
            )

            if model is None:
                return ResetTokenConsumption(ResetTokenOutcome.INVALID)

            request = model.to_domain()
            outcome = request.consume_reset_token(current_time=current_time)
            model.update_from_domain(request)

            return ResetTokenConsumption(outcome, request)

    def revoke(self, request_id: str, *, revoked_at: datetime, reason: str) -> bool:
        with self._session_factory.begin() as session:
            model = session.get(PasswordResetRequestModel, request_id, with_for_update=True)

            if model is None:
                return False

            request = model.to_domain()

            if not request.revoke(revoked_at=revoked_at, reason=reason):
                return False

            model.update_from_domain(request)

            return True

    def revoke_active_by_user(self, user_id: str, *, revoked_at: datetime, reason: str) -> int:
        with self._session_factory.begin() as session:
            revoked = 0

            for model in _lock_user_requests(session, user_id):
                request = model.to_domain()

                if request.revoke(revoked_at=revoked_at, reason=reason):
                    model.update_from_domain(request)
                    revoked += 1

            return revoked

    def list_by_user(self, user_id: str) -> list[PasswordResetRequest]:
        with self._session_factory() as session:
            models = session.scalars(
                select(PasswordResetRequestModel)
                .where(PasswordResetRequestModel.user_id == user_id)
                .order_by(PasswordResetRequestModel.requested_at)
            ).all()

            return [model.to_domain() for model in models]


def _lock_user_requests(session: Session, user_id: str) -> list[PasswordResetRequestModel]:
    return list(
        session.scalars(
            select(PasswordResetRequestModel)
            .where(PasswordResetRequestModel.user_id == user_id)
            .order_by(PasswordResetRequestModel.requested_at)
            .with_for_update()
        ).all()
    )
