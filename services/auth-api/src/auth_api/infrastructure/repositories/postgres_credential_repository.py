"""Repositorio PostgreSQL das credenciais dos usuarios autenticaveis."""

from __future__ import annotations

from sqlalchemy.orm import Session, sessionmaker

from auth_api.domain.user import UserCredential
from auth_api.infrastructure.database.models import UserModel


class PostgresCredentialRepository:
    """Persistencia SQLAlchemy sincrona para credenciais."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get_by_id(self, user_id: str) -> UserCredential | None:
        if not user_id:
            return None

        with self._session_factory() as session:
            user_model = session.get(UserModel, user_id)

            if user_model is None:
                return None

            return UserCredential(
                user_id=user_model.id,
                password_hash=user_model.password_hash,
                roles=user_model.normalized_roles(),
            )

    def save(self, credential: UserCredential) -> None:
        with self._session_factory.begin() as session:
            user_model = session.get(UserModel, credential.user_id)

            if user_model is None:
                session.add(
                    UserModel.create(
                        user_id=credential.user_id,
                        password_hash=credential.password_hash,
                        roles=tuple(credential.roles),
                    )
                )
                return

            user_model.update_from_domain(
                password_hash=credential.password_hash,
                roles=tuple(credential.roles),
            )
