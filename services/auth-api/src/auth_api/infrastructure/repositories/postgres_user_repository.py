"""Repositorio PostgreSQL de usuarios autenticaveis."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.database.models import UserModel


class PostgresUserRepository:
    """Persistencia SQLAlchemy sincrona para usuarios."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get_by_email(self, email: str) -> User | None:
        normalized_email = email.strip().lower()

        if not normalized_email:
            return None

        with self._session_factory() as session:
            user_model = session.scalar(
                select(UserModel).where(UserModel.email == normalized_email)
            )

            if user_model is None:
                return None

            return _to_domain_user(user_model)

    def get_by_id(self, user_id: str) -> User | None:
        if not user_id:
            return None

        with self._session_factory() as session:
            user_model = session.get(UserModel, user_id)

            if user_model is None:
                return None

            return _to_domain_user(user_model)

    def save(self, user: User) -> None:
        normalized_email = user.email.strip().lower()

        with self._session_factory.begin() as session:
            user_model = session.get(UserModel, user.user_id)

            if user_model is None:
                session.add(
                    UserModel.create(
                        user_id=user.user_id,
                        email=normalized_email,
                        password_hash=user.password_hash,
                        status=user.status,
                        roles=tuple(user.roles),
                    )
                )
                return

            user_model.update_from_domain(
                email=normalized_email,
                password_hash=user.password_hash,
                status=user.status,
                roles=tuple(user.roles),
            )


def _to_domain_user(user_model: UserModel) -> User:
    return User(
        user_id=user_model.id,
        email=user_model.email,
        password_hash=user_model.password_hash,
        status=UserStatus(user_model.status),
        roles=user_model.normalized_roles(),
    )
