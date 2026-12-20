"""Fixtures dos testes de integracao com o PostgreSQL."""

from __future__ import annotations

import os
from collections.abc import Iterator

import pytest
from alembic import command
from postgres_structure_support import Structure, alembic_config

from org_api.infrastructure.database import create_database_engine


@pytest.fixture
def structure(monkeypatch: pytest.MonkeyPatch) -> Iterator[Structure]:
    url = os.environ.get("ORG_TEST_POSTGRES_URL") or ""
    monkeypatch.setenv("DATABASE_URL", url)
    command.downgrade(alembic_config(), "base")
    command.upgrade(alembic_config(), "head")
    engine = create_database_engine(url)
    try:
        built = Structure(engine)
        built.seed()
        yield built
    finally:
        engine.dispose()
        command.downgrade(alembic_config(), "base")
