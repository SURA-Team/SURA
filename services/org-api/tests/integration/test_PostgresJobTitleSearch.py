"""Filtro de situacao e `updated_at` dos cargos contra um PostgreSQL de verdade (SPEC-007,
D1 e D2).

Roda so quando ORG_TEST_POSTGRES_URL aponta para um banco vazio e descartavel, por
exemplo:

    ORG_TEST_POSTGRES_URL=postgresql+psycopg://postgres@127.0.0.1:55432/org_test \
        python -m pytest tests/integration
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config

from org_api.application.history_recorder import NO_HISTORY
from org_api.application.ports.job_title_repository import JobTitleQuery, JobTitleSortBy
from org_api.domain.job_title import JobTitle, JobTitleData, JobTitleStatus
from org_api.domain.status_filter import StatusFilter, selected_statuses
from org_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import PostgresJobTitleRepository

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 10, 29, 12, 0, tzinfo=UTC)

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina ORG_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def repositorio(monkeypatch: pytest.MonkeyPatch) -> Iterator[PostgresJobTitleRepository]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    try:
        yield PostgresJobTitleRepository(create_session_factory(engine))
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def _job_title(number: int, name: str) -> JobTitle:
    return JobTitle.new(f"jt-{number}", f"CAR-{number:04d}", JobTitleData(name=name), NOW)


def _query(status: StatusFilter | None, limit: int = 20) -> JobTitleQuery:
    return JobTitleQuery(
        statuses=selected_statuses(status, JobTitleStatus),
        search=None,
        sort_by=JobTitleSortBy.NAME,
        descending=False,
        offset=0,
        limit=limit,
    )


def test_StatusAllDevolveAtivosEInativosComOTotalDosDois(
    repositorio: PostgresJobTitleRepository,
) -> None:
    repositorio.save(_job_title(1, "Auxiliar"), NO_HISTORY)
    repositorio.save(_job_title(2, "Camareira").inactivate(NOW), NO_HISTORY)
    repositorio.save(_job_title(3, "Recepcionista"), NO_HISTORY)

    every = repositorio.list_page(_query(StatusFilter.ALL, limit=2))
    default = repositorio.list_page(_query(None))
    inactive = repositorio.list_page(_query(StatusFilter.INACTIVE))

    assert ([item.name for item in every.items], every.total_items) == (
        ["Auxiliar", "Camareira"],
        3,
    )
    assert ([item.name for item in default.items], default.total_items) == (
        ["Auxiliar", "Recepcionista"],
        2,
    )
    assert [item.name for item in inactive.items] == ["Camareira"]


def test_UpdatedAtLidoEOGravado(repositorio: PostgresJobTitleRepository) -> None:
    repositorio.save(_job_title(1, "Recepcionista"), NO_HISTORY)
    later = NOW + timedelta(hours=2, microseconds=123456)
    repositorio.save(repositorio.get_by_id("jt-1").inactivate(later), NO_HISTORY)

    job_title = repositorio.get_by_id("jt-1")

    assert job_title.created_at == NOW
    assert job_title.updated_at == later
