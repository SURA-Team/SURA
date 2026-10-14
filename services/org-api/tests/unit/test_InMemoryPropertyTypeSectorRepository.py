"""Repositorio em memoria dos setores por tipo (TASK-ORG-002, ADR-017)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from org_api.application.errors import PreconditionFailedError
from org_api.application.ports.property_type_sector_inspector import (
    NoPropertyTypeSectorInspector,
)
from org_api.application.ports.sector_catalog import SectorRef
from org_api.domain.property import PropertyType
from org_api.infrastructure.repositories import (
    EmptySectorCatalog,
    InMemoryPropertyTypeSectorRepository,
    InMemorySectorCatalog,
)


def test_TipoSemVinculoDevolveListaVaziaNaVersaoUm() -> None:
    current = InMemoryPropertyTypeSectorRepository().get(PropertyType.HEADQUARTERS)

    assert (current.sector_ids, current.version) == ((), 1)


def test_SubstituirComAVersaoAtualGravaESobeAVersao() -> None:
    repository = InMemoryPropertyTypeSectorRepository()

    replaced = repository.replace(PropertyType.HOTEL, ("a", "b"), expected_version=1)

    assert (replaced.sector_ids, replaced.version) == (("a", "b"), 2)
    assert repository.get(PropertyType.HOTEL) == replaced


def test_SubstituirComVersaoDesatualizadaFalhaENadaMuda() -> None:
    repository = InMemoryPropertyTypeSectorRepository()
    repository.replace(PropertyType.HOTEL, ("a",), expected_version=1)

    with pytest.raises(PreconditionFailedError):
        repository.replace(PropertyType.HOTEL, ("b",), expected_version=1)

    assert repository.get(PropertyType.HOTEL).sector_ids == ("a",)


def test_CadaTipoTemASuaListaEASuaVersao() -> None:
    repository = InMemoryPropertyTypeSectorRepository()
    repository.replace(PropertyType.HOTEL, ("a",), expected_version=1)

    assert repository.get(PropertyType.HEADQUARTERS).version == 1
    assert repository.get(PropertyType.HEADQUARTERS).sector_ids == ()


def test_RepetidosViramConjunto() -> None:
    repository = InMemoryPropertyTypeSectorRepository()

    replaced = repository.replace(PropertyType.HOTEL, ("a", "a", "b"), expected_version=1)

    assert replaced.sector_ids == ("a", "b")


def test_PresencaDoSetorSaiDosTiposAosQuaisEleEstaVinculado() -> None:
    repository = InMemoryPropertyTypeSectorRepository()
    repository.replace(PropertyType.HOTEL, ("a", "b"), expected_version=1)
    repository.replace(PropertyType.HEADQUARTERS, ("b",), expected_version=1)

    assert repository.types_of_sector("a") == (PropertyType.HOTEL,)
    assert set(repository.types_of_sector("b")) == {PropertyType.HOTEL, PropertyType.HEADQUARTERS}


def test_RetiradoOUltimoVinculoOTipoSaiDaPresenca() -> None:
    repository = InMemoryPropertyTypeSectorRepository()
    repository.replace(PropertyType.HOTEL, ("a",), expected_version=1)
    repository.replace(PropertyType.HOTEL, (), expected_version=2)

    assert repository.types_of_sector("a") == ()


def test_SetorSemVinculoAlgumTemPresencaVaziaENaoErro() -> None:
    assert InMemoryPropertyTypeSectorRepository().types_of_sector("qualquer") == ()


def test_DuasSubstituicoesSimultaneasDaMesmaVersaoSoUmaPassa() -> None:
    repository = InMemoryPropertyTypeSectorRepository()
    barrier = Barrier(8)

    def write(number: int) -> str:
        barrier.wait()
        try:
            repository.replace(PropertyType.HOTEL, (f"s{number}",), expected_version=1)
        except PreconditionFailedError:
            return "412"
        return "ok"

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(write, range(8)))

    assert results.count("ok") == 1
    assert results.count("412") == 7
    assert repository.get(PropertyType.HOTEL).version == 2


def test_CatalogoVazioNaoConheceSetorAlgum() -> None:
    assert EmptySectorCatalog().find_by_ids(["a", "b"]) == {}


def test_CatalogoEmMemoriaDevolveSoOsQueExistem() -> None:
    catalog = InMemorySectorCatalog([SectorRef("a", "Recepção"), SectorRef("b", "Financeiro")])

    found = catalog.find_by_ids(["a", "x"])

    assert found == {"a": SectorRef("a", "Recepção")}


def test_InspetorPadraoNaoBloqueiaRetirada() -> None:
    assert NoPropertyTypeSectorInspector().inspect_removal(PropertyType.HOTEL, ["a"]) == ()
