"""Repositorio PostgreSQL da senha temporaria do convite e da reativacao (ADR-026, ADR-056)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from auth_api.domain.temporary_password import (
    REISSUED_REASON,
    TemporaryPassword,
    TemporaryPasswordPurpose,
)
from auth_api.infrastructure.database.models import TemporaryPasswordModel, UserModel


class PostgresTemporaryPasswordRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def find_by_idempotency_key(self, user_id: str, idempotency_key: str) -> TemporaryPassword | None:
        with self._session_factory() as session:
            model = _by_key(session, user_id, idempotency_key)
            return model.to_domain() if model else None

    def find_active(self, user_id: str) -> TemporaryPassword | None:
        with self._session_factory() as session:
            model = session.scalar(
                select(TemporaryPasswordModel).where(
                    TemporaryPasswordModel.user_id == user_id,
                    TemporaryPasswordModel.invalidated_at.is_(None),
                )
            )
            return model.to_domain() if model else None

    def has_definitive_password(self, user_id: str) -> bool:
        with self._session_factory() as session:
            model = session.get(UserModel, user_id)
            return model is not None and model.password_hash is not None

    def issue(
        self,
        temporary_password: TemporaryPassword,
        before_commit: Callable[[], None],
        *,
        purpose: TemporaryPasswordPurpose = TemporaryPasswordPurpose.INVITATION,
    ) -> TemporaryPassword:
        user_id = temporary_password.user_id

        try:
            with self._session_factory.begin() as session:
                # A linha do usuario serializa as emissoes simultaneas dele (FOR UPDATE).
                user = session.get(UserModel, user_id, with_for_update=True)
                if user is None:
                    # Convidado sem senha definitiva: so a credencial, para a FK das sessoes.
                    session.add(UserModel.create(user_id=user_id, password_hash=None, roles=()))
                    session.flush()

                existing = _by_key(session, user_id, temporary_password.idempotency_key)
                if existing is not None:
                    return existing.to_domain()

                # Na mesma transacao da emissao: a senha anterior a inativacao nunca volta a
                # valer, e a falha no envio a mantem como estava (ADR-056, item 3).
                if user is not None and purpose is TemporaryPasswordPurpose.REACTIVATION:
                    user.password_hash = None

                session.execute(
                    update(TemporaryPasswordModel)
                    .where(
                        TemporaryPasswordModel.user_id == user_id,
                        TemporaryPasswordModel.invalidated_at.is_(None),
                    )
                    .values(
                        invalidated_at=temporary_password.issued_at,
                        invalidation_reason=REISSUED_REASON,
                    )
                )
                session.add(TemporaryPasswordModel.create(temporary_password))
                session.flush()
                # Excecao aqui (ex.: e-mail recusado) desfaz a emissao inteira.
                before_commit()

                return temporary_password
        except IntegrityError:
            # Emissao concorrente com a mesma chave, ou a primeira credencial criada em
            # paralelo: a que confirmou primeiro vale.
            existing_issue = self.find_by_idempotency_key(user_id, temporary_password.idempotency_key)
            if existing_issue is not None:
                return existing_issue
            raise

    def invalidate_active(self, user_id: str, invalidated_at: datetime, reason: str) -> int:
        with self._session_factory.begin() as session:
            # Mesma trava da emissao: um cancelamento durante um reenvio espera o reenvio
            # confirmar e invalida tambem a senha nova, que o UPDATE sozinho nao enxergaria.
            session.get(UserModel, user_id, with_for_update=True)
            result = session.execute(
                update(TemporaryPasswordModel)
                .where(
                    TemporaryPasswordModel.user_id == user_id,
                    TemporaryPasswordModel.invalidated_at.is_(None),
                )
                .values(invalidated_at=invalidated_at, invalidation_reason=reason)
            )
            return result.rowcount or 0


def _by_key(session: Session, user_id: str, idempotency_key: str) -> TemporaryPasswordModel | None:
    return session.scalar(
        select(TemporaryPasswordModel).where(
            TemporaryPasswordModel.user_id == user_id,
            TemporaryPasswordModel.idempotency_key == idempotency_key,
        )
    )
