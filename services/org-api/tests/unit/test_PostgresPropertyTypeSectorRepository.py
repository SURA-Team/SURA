"""Repositorio SQL dos setores por tipo, exercitado em SQLite em memoria (TASK-ORG-002)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from sqlalchemy.pool import StaticPool

from org_api.application.errors import PreconditionFailedError
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.property import PropertyType
from org_api.domain.sector import Sector, SectorType
from org_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    PostgresPropertyTypeSectorRepository,
    PostgresSectorRepository,
)

# Setores ativos cadastrados antes de cada teste: a gravacao do vinculo confere que os
# setores existem e estao ativos (TASK-ORG-015).
SECTOR_IDS = ("a", "b", "c", "z")


def _repository() -> PostgresPropertyTypeSectorRepository:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = create_session_factory(engine)
    sectors = PostgresSectorRepository(session_factory)
    for sector_id in SECTOR_IDS:
        sectors.save(
            Sector.new(sector_id, sector_id, SectorType.OPERATIONAL, datetime(2026, 10, 20, tzinfo=UTC), code=f"SET-{sector_id}"), NO_HISTORY
        )
    return PostgresPropertyTypeSectorRepository(session_factory)


def test_TipoSemLinhaDeVersaoDevolveListaVaziaNaVersaoUm() -> None:
    current = _repository().get(PropertyType.HOTEL)

    assert (current.sector_ids, current.version) == ((), 1)


def test_SubstituirGravaAListaNaOrdemEnviadaESobeAVersao() -> None:
    repository = _repository()

    replaced = repository.replace(PropertyType.HOTEL, ("b", "a", "c"), expected_version=1, history=NO_HISTORY)

    assert (replaced.sector_ids, replaced.version) == (("b", "a", "c"), 2)
    assert repository.get(PropertyType.HOTEL) == replaced


def test_SubstituirTrocaAListaInteiraEMantemOsOutrosTipos() -> None:
    repository = _repository()
    repository.replace(PropertyType.HOTEL, ("a", "b"), expected_version=1, history=NO_HISTORY)
    repository.replace(PropertyType.HEADQUARTERS, ("z",), expected_version=1, history=NO_HISTORY)

    repository.replace(PropertyType.HOTEL, ("c",), expected_version=2, history=NO_HISTORY)

    assert repository.get(PropertyType.HOTEL).sector_ids == ("c",)
    assert repository.get(PropertyType.HEADQUARTERS).sector_ids == ("z",)
    assert repository.get(PropertyType.HEADQUARTERS).version == 2


def test_VersaoDesatualizadaFalhaENadaMuda() -> None:
    repository = _repository()
    repository.replace(PropertyType.HOTEL, ("a",), expected_version=1, history=NO_HISTORY)

    with pytest.raises(PreconditionFailedError):
        repository.replace(PropertyType.HOTEL, ("b",), expected_version=1, history=NO_HISTORY)

    stored = repository.get(PropertyType.HOTEL)
    assert (stored.sector_ids, stored.version) == (("a",), 2)


def test_ListaVaziaLimpaOTipo() -> None:
    repository = _repository()
    repository.replace(PropertyType.HOTEL, ("a",), expected_version=1, history=NO_HISTORY)

    cleared = repository.replace(PropertyType.HOTEL, (), expected_version=2, history=NO_HISTORY)

    assert (cleared.sector_ids, cleared.version) == ((), 3)
    assert repository.get(PropertyType.HOTEL).sector_ids == ()


def test_PresencaSaiDosTiposVinculadosEFicaVaziaSemVinculo() -> None:
    repository = _repository()
    repository.replace(PropertyType.HOTEL, ("a", "b"), expected_version=1, history=NO_HISTORY)
    repository.replace(PropertyType.HEADQUARTERS, ("b",), expected_version=1, history=NO_HISTORY)

    assert repository.types_of_sector("a") == (PropertyType.HOTEL,)
    assert repository.types_of_sector("b") == (PropertyType.HOTEL, PropertyType.HEADQUARTERS)
    assert repository.types_of_sector("nenhum") == ()

    repository.replace(PropertyType.HOTEL, (), expected_version=2, history=NO_HISTORY)
    assert repository.types_of_sector("a") == ()
