"""Repositorio SQL dos cargos por setor, exercitado em SQLite em memoria (TASK-ORG-010)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from sqlalchemy.pool import StaticPool

from org_api.application.errors import PreconditionFailedError, UnknownJobTitlesError
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.job_title import JobTitle, JobTitleData
from org_api.domain.sector import Sector, SectorAlreadyInactiveError, SectorType
from org_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    PostgresJobTitleRepository,
    PostgresSectorJobTitleRepository,
    PostgresSectorRepository,
)

NOW = datetime(2026, 10, 20, tzinfo=UTC)


def _repository() -> PostgresSectorJobTitleRepository:
    """Cadastra os setores s1 e s2 ativos e s3 inativo, e os cargos a e b ativos e x inativo."""

    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = create_session_factory(engine)

    sectors = PostgresSectorRepository(session_factory)
    for sector_id in ("s1", "s2", "s3"):
        sectors.save(Sector.new(sector_id, sector_id, SectorType.OPERATIONAL, NOW, code=f"SET-{sector_id}"), NO_HISTORY)
    sectors.save(sectors.get_by_id("s3").inactivated(NOW), NO_HISTORY)

    job_titles = PostgresJobTitleRepository(session_factory)
    for number, job_title_id in enumerate(("a", "b", "x"), start=1):
        job_titles.save(
            JobTitle.new(job_title_id, f"CAR-{number:04d}", JobTitleData(name=job_title_id), NOW), NO_HISTORY
        )
    job_titles.save(job_titles.get_by_id("x").inactivate(NOW), NO_HISTORY)

    return PostgresSectorJobTitleRepository(session_factory)


def test_SetorSemLinhaDeVersaoDevolveListaVaziaNaVersaoUm() -> None:
    current = _repository().get("s1")

    assert (current.job_title_ids, current.version) == ((), 1)


def test_SubstituirGravaAListaNaOrdemEnviadaESobeAVersao() -> None:
    repository = _repository()

    replaced = repository.replace("s1", ("b", "a"), expected_version=1, history=NO_HISTORY)

    assert (replaced.job_title_ids, replaced.version) == (("b", "a"), 2)
    assert repository.get("s1") == replaced


def test_SubstituirTrocaAListaInteiraEMantemOsOutrosSetores() -> None:
    repository = _repository()
    repository.replace("s1", ("a", "b"), expected_version=1, history=NO_HISTORY)
    repository.replace("s2", ("a",), expected_version=1, history=NO_HISTORY)

    repository.replace("s1", ("b",), expected_version=2, history=NO_HISTORY)

    assert repository.get("s1").job_title_ids == ("b",)
    assert repository.get("s2").job_title_ids == ("a",)
    assert repository.sectors_listing("a") == ("s2",)


def test_VersaoDesatualizadaFalhaENadaMuda() -> None:
    repository = _repository()
    repository.replace("s1", ("a",), expected_version=1, history=NO_HISTORY)

    with pytest.raises(PreconditionFailedError):
        repository.replace("s1", ("b",), expected_version=1, history=NO_HISTORY)

    stored = repository.get("s1")
    assert (stored.job_title_ids, stored.version) == (("a",), 2)


def test_SetorInativoNaoRecebeCargosNaGravacao() -> None:
    repository = _repository()

    with pytest.raises(SectorAlreadyInactiveError):
        repository.replace("s3", ("a",), expected_version=1, history=NO_HISTORY)

    assert repository.get("s3").job_title_ids == ()


@pytest.mark.parametrize("job_title_id", ["x", "nao-existe"])
def test_CargoInativoOuInexistenteERecusadoNaGravacao(job_title_id: str) -> None:
    repository = _repository()

    with pytest.raises(UnknownJobTitlesError):
        repository.replace("s1", ("a", job_title_id), expected_version=1, history=NO_HISTORY)

    stored = repository.get("s1")
    assert (stored.job_title_ids, stored.version) == ((), 1)


def test_CargoInativadoDepoisDeEntrarNaListaPodeContinuarNaGravacao() -> None:
    repository = _repository()
    repository.replace("s1", ("a",), expected_version=1, history=NO_HISTORY)
    job_titles = PostgresJobTitleRepository(repository._session_factory)
    job_titles.save(job_titles.get_by_id("a").inactivate(NOW), NO_HISTORY)

    replaced = repository.replace("s1", ("a", "b"), expected_version=2, history=NO_HISTORY)

    assert replaced.job_title_ids == ("a", "b")
    with pytest.raises(UnknownJobTitlesError):
        repository.replace("s2", ("a",), expected_version=1, history=NO_HISTORY)
