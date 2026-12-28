"""Fixtures compartilhadas dos testes do notifications-api."""

from __future__ import annotations

import os
from collections.abc import Iterator

import pytest
from notifications_app import NotificationsTestApp, build_notifications_app
from notifications_database import (
    POSTGRES_URL_ENV,
    migrate_from_scratch,
    new_engine,
    postgres_url,
    truncate_all,
)
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from notifications_api.infrastructure.database import create_session_factory
from notifications_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork


@pytest.fixture(scope="session")
def notifications_engine() -> Iterator[Engine]:
    """Banco migrado do zero uma vez por sessao; pula sem `NOTIFICATIONS_TEST_POSTGRES_URL`."""

    if not os.environ.get(POSTGRES_URL_ENV):
        pytest.skip(f"Defina {POSTGRES_URL_ENV} para rodar contra um PostgreSQL de verdade.")
    engine = new_engine()
    migrate_from_scratch(engine, postgres_url())
    yield engine
    engine.dispose()


@pytest.fixture
def clean_engine(notifications_engine: Engine) -> Engine:
    truncate_all(notifications_engine)
    return notifications_engine


@pytest.fixture
def session(clean_engine: Engine) -> Iterator[Session]:
    with Session(clean_engine, expire_on_commit=False) as db_session:
        yield db_session


@pytest.fixture
def unit_of_work(clean_engine: Engine) -> PostgresUnitOfWork:
    return PostgresUnitOfWork(create_session_factory(clean_engine))


@pytest.fixture
def notifications_app(clean_engine: Engine) -> NotificationsTestApp:
    """App real com o banco de teste limpo e dubles das outras dependencias."""

    return build_notifications_app(clean_engine)


@pytest.fixture
def dispatch_app(clean_engine: Engine) -> NotificationsTestApp:
    """App real com o despacho imediato ligado e o push no emissor simulado (D4)."""

    return build_notifications_app(clean_engine, dispatch=True)
