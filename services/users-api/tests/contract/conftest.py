from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool

from users_api.api.dependencies import get_user_repository
from users_api.infrastructure.database import (
    Base,
    UserModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_user_repository import PostgresUserRepository
from users_api.main import app

USERS = [
    ("user-1", "adriana.almeida@exemplo.com", "active"),
    ("user-2", "bruno.carvalho@exemplo.com", "inactive"),
]


@pytest.fixture
def client() -> Iterator[TestClient]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = create_session_factory(engine)

    with session_factory.begin() as session:
        session.add_all(UserModel(id=i, email=e, status=s) for i, e, s in USERS)

    app.dependency_overrides[get_user_repository] = lambda: PostgresUserRepository(session_factory)

    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
