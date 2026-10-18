"""Repositorio PostgreSQL das identidades de usuario."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from users_api.domain.user import UserIdentity
from users_api.infrastructure.database import UserModel


class PostgresUserRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def find_by_email(self, email: str) -> UserIdentity | None:
        with self._session_factory() as session:
            model = session.scalar(select(UserModel).where(UserModel.email == email))

            return model.to_domain() if model is not None else None

    def get_by_id(self, user_id: str) -> UserIdentity | None:
        with self._session_factory() as session:
            model = session.get(UserModel, user_id)

            return model.to_domain() if model is not None else None
