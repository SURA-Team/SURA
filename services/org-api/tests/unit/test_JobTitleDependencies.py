"""Escolha dos adaptadores do catalogo de cargos pelo backend configurado."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from org_api.api import dependencies
from org_api.infrastructure.repositories import (
    InMemoryCodeSequence,
    InMemoryJobTitleRepository,
    PostgresCodeSequence,
    PostgresJobTitleRepository,
)
from org_api.settings import load_org_settings


@pytest.fixture(autouse=True)
def _limpar_caches() -> Iterator[None]:
    dependencies.get_session_factory.cache_clear()
    yield
    dependencies.get_session_factory.cache_clear()


def test_BackendMemoryUsaRepositorioESequenciaEmMemoria() -> None:
    settings = load_org_settings({})

    assert isinstance(dependencies.build_job_title_repository(settings), InMemoryJobTitleRepository)
    assert isinstance(dependencies.build_job_title_code_sequence(settings), InMemoryCodeSequence)


def test_BackendPostgresUsaRepositorioESequenciaDoPostgres(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = load_org_settings(
        {"ORG_REPOSITORY_BACKEND": "postgres", "DATABASE_URL": "sqlite+pysqlite:///:memory:"}
    )
    monkeypatch.setattr(dependencies, "get_org_settings", lambda: settings)

    assert isinstance(dependencies.build_job_title_repository(settings), PostgresJobTitleRepository)
    assert isinstance(dependencies.build_job_title_code_sequence(settings), PostgresCodeSequence)
