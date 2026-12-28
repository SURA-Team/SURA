"""Os testes de integracao reaproveitam as amostras de `tests/unit`."""

from __future__ import annotations

import os
import sys
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from folder_harness import FolderHarness
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from files_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from files_api.infrastructure.repositories import (
    PostgresFileRepository,
    PostgresFolderRepository,
)

UNIT_TESTS = Path(__file__).resolve().parents[1] / "unit"
if str(UNIT_TESTS) not in sys.path:
    sys.path.append(str(UNIT_TESTS))

POSTGRES_URL = os.environ.get("FILES_POSTGRES_URL", "")
SERVICE_ROOT = Path(__file__).resolve().parents[2]


@contextmanager
def _migrated_postgres(monkeypatch: pytest.MonkeyPatch) -> Iterator[sessionmaker[Session]]:
    """Banco novo com as migrations aplicadas; e apagado no fim do teste."""

    name = f"files_test_{uuid.uuid4().hex[:12]}"
    admin = create_database_engine(POSTGRES_URL, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'CREATE DATABASE "{name}"'))
    url = make_url(admin.url).set(database=name).render_as_string(hide_password=False)
    engine = None
    try:
        monkeypatch.setenv("DATABASE_URL", url)
        config = Config(str(SERVICE_ROOT / "alembic.ini"))
        config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
        command.upgrade(config, "head")
        engine = create_database_engine(url)
        yield create_session_factory(engine)
    finally:
        if engine is not None:
            engine.dispose()
        with admin.connect() as connection:
            connection.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        admin.dispose()


def _harness(factory: sessionmaker[Session]) -> FolderHarness:
    return FolderHarness(
        folders=PostgresFolderRepository(factory), files=PostgresFileRepository(factory)
    )


@pytest.fixture(params=["sqlite", "postgres"])
def harness(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> Iterator[FolderHarness]:
    """Servicos de pasta sobre os repositorios SQL, com Usuarios e Estrutura falsos.

    Em SQLite roda sempre; com `FILES_POSTGRES_URL`, tambem num PostgreSQL de verdade.
    """

    if request.param == "postgres":
        if not POSTGRES_URL:
            pytest.skip("Defina FILES_POSTGRES_URL com um PostgreSQL de pe para rodar.")
        with _migrated_postgres(monkeypatch) as factory:
            yield _harness(factory)
        return
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield _harness(create_session_factory(engine))
    engine.dispose()


@pytest.fixture
def postgres_factory(monkeypatch: pytest.MonkeyPatch) -> Iterator[sessionmaker[Session]]:
    """So PostgreSQL: o SQLite ignora o `SELECT ... FOR UPDATE`."""

    if not POSTGRES_URL:
        pytest.skip("Defina FILES_POSTGRES_URL com um PostgreSQL de pe para rodar.")
    with _migrated_postgres(monkeypatch) as factory:
        yield factory
