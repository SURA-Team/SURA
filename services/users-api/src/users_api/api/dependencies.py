"""Dependencias FastAPI do users-api."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.identity_queries import IdentityQueries
from users_api.application.ports.user_repository import UserRepository
from users_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_user_repository import PostgresUserRepository
from users_api.settings import UsersSettings, load_users_settings


@lru_cache
def get_users_settings() -> UsersSettings:
    return load_users_settings()


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return create_session_factory(create_database_engine(get_users_settings().database_url))


def get_user_repository() -> UserRepository:
    return PostgresUserRepository(get_session_factory())


def get_identity_queries(
    repository: Annotated[UserRepository, Depends(get_user_repository)],
) -> IdentityQueries:
    return IdentityQueries(repository)
