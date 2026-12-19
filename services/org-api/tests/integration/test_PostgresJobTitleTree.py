"""Arvore de cargos contra um PostgreSQL de verdade (TASK-ORG-057, ADR-030).

Confere a consulta recursiva e a trava que impede duas definicoes simultaneas de formar
um ciclo. Roda so quando ORG_TEST_POSTGRES_URL aponta para um banco vazio e descartavel,
por exemplo:

    ORG_TEST_POSTGRES_URL=postgresql+psycopg://postgres@127.0.0.1:55432/org_test \
        python -m pytest tests/integration
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from threading import Barrier

import pytest
from alembic import command
from alembic.config import Config

from org_api.application.errors import JobTitleHierarchyCycleError
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.job_title import JobTitle, JobTitleData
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


def _save(repository: PostgresJobTitleRepository, number: int) -> str:
    job_title = JobTitle.new(
        job_title_id=f"job-title-{number}",
        code=f"CAR-{number:04d}",
        data=JobTitleData(name=f"Cargo {number}"),
        created_at=NOW,
    )
    repository.save(job_title, NO_HISTORY)
    return job_title.job_title_id


def test_ConsultaRecursivaDevolveTodosOsNiveis(repositorio) -> None:
    a, b, c, d = (_save(repositorio, number) for number in range(1, 5))
    repositorio.update_parent(b, a, updated_at=NOW, history=NO_HISTORY)
    repositorio.update_parent(c, b, updated_at=NOW, history=NO_HISTORY)
    repositorio.update_parent(d, c, updated_at=NOW, history=NO_HISTORY)

    assert repositorio.descendant_ids(a) == {b, c, d}
    assert repositorio.descendant_ids(c) == {d}


def test_CicloERecusadoSemGravar(repositorio) -> None:
    a, b, c = (_save(repositorio, number) for number in range(1, 4))
    repositorio.update_parent(b, a, updated_at=NOW, history=NO_HISTORY)
    repositorio.update_parent(c, b, updated_at=NOW, history=NO_HISTORY)

    with pytest.raises(JobTitleHierarchyCycleError):
        repositorio.update_parent(a, c, updated_at=NOW, history=NO_HISTORY)

    assert repositorio.get_by_id(a).parent_job_title_id is None


def test_DefinicoesSimultaneasOpostasNuncaFormamCiclo(repositorio) -> None:
    # "A abaixo de B" e "B abaixo de A" ao mesmo tempo: so uma pode vencer.
    for round_number in range(20):
        a = _save(repositorio, 100 + 2 * round_number)
        b = _save(repositorio, 101 + 2 * round_number)
        barrier = Barrier(2)

        def place(pair: tuple[str, str], barrier: Barrier = barrier) -> str:
            child, parent = pair
            barrier.wait()
            try:
                repositorio.update_parent(child, parent, updated_at=NOW, history=NO_HISTORY)
            except JobTitleHierarchyCycleError:
                return "ciclo"
            return "gravado"

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = sorted(pool.map(place, [(a, b), (b, a)]))

        assert results == ["ciclo", "gravado"]
        parents = {
            repositorio.get_by_id(a).parent_job_title_id,
            repositorio.get_by_id(b).parent_job_title_id,
        }
        assert None in parents
