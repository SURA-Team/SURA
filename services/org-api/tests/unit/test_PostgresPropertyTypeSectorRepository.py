"""Repositorio SQL dos setores por tipo, exercitado em SQLite em memoria (TASK-ORG-002)."""

from __future__ import annotations

import pytest
from sqlalchemy.pool import StaticPool

from org_api.application.errors import PreconditionFailedError
from org_api.domain.property import PropertyType
from org_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import PostgresPropertyTypeSectorRepository


def _repository() -> PostgresPropertyTypeSectorRepository:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return PostgresPropertyTypeSectorRepository(create_session_factory(engine))


def test_TipoSemLinhaDeVersaoDevolveListaVaziaNaVersaoUm() -> None:
    current = _repository().get(PropertyType.HOTEL)

    assert (current.sector_ids, current.version) == ((), 1)


def test_SubstituirGravaAListaNaOrdemEnviadaESobeAVersao() -> None:
    repository = _repository()

    replaced = repository.replace(PropertyType.HOTEL, ("b", "a", "c"), expected_version=1)

    assert (replaced.sector_ids, replaced.version) == (("b", "a", "c"), 2)
    assert repository.get(PropertyType.HOTEL) == replaced


def test_SubstituirTrocaAListaInteiraEMantemOsOutrosTipos() -> None:
    repository = _repository()
    repository.replace(PropertyType.HOTEL, ("a", "b"), expected_version=1)
    repository.replace(PropertyType.HEADQUARTERS, ("z",), expected_version=1)

    repository.replace(PropertyType.HOTEL, ("c",), expected_version=2)

    assert repository.get(PropertyType.HOTEL).sector_ids == ("c",)
    assert repository.get(PropertyType.HEADQUARTERS).sector_ids == ("z",)
    assert repository.get(PropertyType.HEADQUARTERS).version == 2


def test_VersaoDesatualizadaFalhaENadaMuda() -> None:
    repository = _repository()
    repository.replace(PropertyType.HOTEL, ("a",), expected_version=1)

    with pytest.raises(PreconditionFailedError):
        repository.replace(PropertyType.HOTEL, ("b",), expected_version=1)

    stored = repository.get(PropertyType.HOTEL)
    assert (stored.sector_ids, stored.version) == (("a",), 2)


def test_ListaVaziaLimpaOTipo() -> None:
    repository = _repository()
    repository.replace(PropertyType.HOTEL, ("a",), expected_version=1)

    cleared = repository.replace(PropertyType.HOTEL, (), expected_version=2)

    assert (cleared.sector_ids, cleared.version) == ((), 3)
    assert repository.get(PropertyType.HOTEL).sector_ids == ()


def test_PresencaSaiDosTiposVinculadosEFicaVaziaSemVinculo() -> None:
    repository = _repository()
    repository.replace(PropertyType.HOTEL, ("a", "b"), expected_version=1)
    repository.replace(PropertyType.HEADQUARTERS, ("b",), expected_version=1)

    assert repository.types_of_sector("a") == (PropertyType.HOTEL,)
    assert repository.types_of_sector("b") == (PropertyType.HOTEL, PropertyType.HEADQUARTERS)
    assert repository.types_of_sector("nenhum") == ()

    repository.replace(PropertyType.HOTEL, (), expected_version=2)
    assert repository.types_of_sector("a") == ()
