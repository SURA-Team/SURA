"""Lista de cargos do setor contra um PostgreSQL de verdade (TASK-ORG-010).

Rodam so quando ORG_TEST_POSTGRES_URL aponta para um banco vazio e descartavel.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from org_api.application.errors import JobTitleInUseError, UnknownJobTitlesError
from org_api.domain.job_title import JobTitle, JobTitleData
from org_api.domain.sector import Sector, SectorAlreadyInactiveError, SectorType
from org_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    PostgresJobTitleRepository,
    PostgresSectorJobTitleRepository,
    PostgresSectorRepository,
)

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 10, 20, tzinfo=UTC)

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina ORG_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def banco(monkeypatch: pytest.MonkeyPatch) -> Iterator[object]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    try:
        yield engine
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def _repositorio(engine) -> PostgresSectorJobTitleRepository:
    """Cadastra os setores s1 (ativo) e s2 (inativo) e os cargos a e b (ativos)."""

    session_factory = create_session_factory(engine)
    sectors = PostgresSectorRepository(session_factory)
    for sector_id in ("s1", "s2"):
        sectors.save(Sector.new(sector_id, sector_id, SectorType.OPERATIONAL, NOW, code=f"SET-{sector_id}"))
    sectors.save(sectors.get_by_id("s2").inactivated(NOW))

    job_titles = PostgresJobTitleRepository(session_factory)
    for number, job_title_id in enumerate(("a", "b"), start=1):
        job_titles.save(
            JobTitle.new(job_title_id, f"CAR-{number:04d}", JobTitleData(name=job_title_id), NOW)
        )

    return PostgresSectorJobTitleRepository(session_factory)


def test_SubstituicaoGravaAListaESobeAVersao(banco) -> None:
    repository = _repositorio(banco)

    repository.replace("s1", ("b", "a"), expected_version=1)

    stored = repository.get("s1")
    assert (stored.job_title_ids, stored.version) == (("b", "a"), 2)
    assert repository.sectors_listing("a") == ("s1",)


def test_SetorInativoECargoInexistenteSaoRecusadosNaGravacao(banco) -> None:
    repository = _repositorio(banco)

    with pytest.raises(SectorAlreadyInactiveError):
        repository.replace("s2", ("a",), expected_version=1)
    with pytest.raises(UnknownJobTitlesError):
        repository.replace("s1", ("a", "nao-existe"), expected_version=1)

    assert repository.get("s1").job_title_ids == ()


def test_BancoNaoApagaCargoQueConstaDaListaDeUmSetor(banco) -> None:
    repository = _repositorio(banco)
    repository.replace("s1", ("a",), expected_version=1)

    with pytest.raises(IntegrityError), banco.begin() as connection:
        connection.execute(text("delete from job_titles where id = 'a'"))


def test_BancoRecusaVinculoComCargoQueNaoExiste(banco) -> None:
    _repositorio(banco)

    with pytest.raises(IntegrityError), banco.begin() as connection:
        connection.execute(
            text(
                "insert into sector_job_titles (sector_id, job_title_id, position)"
                " values ('s1', 'nao-existe', 0)"
            )
        )


def test_ExclusaoQuePerdeACorridaParaUmVinculoRespondeCargoEmUso(banco) -> None:
    """O servico conferiu o uso antes; o cargo entrou numa lista no intervalo."""

    _repositorio(banco).replace("s1", ("a",), expected_version=1)
    job_titles = PostgresJobTitleRepository(create_session_factory(banco))

    with pytest.raises(JobTitleInUseError) as error:
        job_titles.delete("a")

    assert (error.value.sectors_count, error.value.linked_users_count) == (1, 0)
    assert job_titles.get_by_id("a") is not None
