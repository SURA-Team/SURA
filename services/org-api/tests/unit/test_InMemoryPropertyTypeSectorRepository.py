"""Repositorio em memoria dos setores por tipo (TASK-ORG-002, ADR-017)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from threading import Barrier, Thread

import pytest

from org_api.application.errors import PreconditionFailedError, UnknownSectorsError
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.ports.property_type_sector_inspector import (
    NoPropertyTypeSectorInspector,
    SectorRemovalLinks,
)
from org_api.application.ports.sector_catalog import SectorRef
from org_api.domain.property import PropertyType
from org_api.domain.sector import Sector, SectorType
from org_api.infrastructure.repositories import (
    InMemoryPropertyTypeSectorRepository,
    InMemorySectorCatalog,
    InMemorySectorRepository,
)

NOW = datetime(2026, 10, 21, 12, 0, tzinfo=UTC)


def test_TipoSemVinculoDevolveListaVaziaNaVersaoUm() -> None:
    current = InMemoryPropertyTypeSectorRepository().get(PropertyType.HEADQUARTERS)

    assert (current.sector_ids, current.version) == ((), 1)


def test_SubstituirComAVersaoAtualGravaESobeAVersao() -> None:
    repository = InMemoryPropertyTypeSectorRepository()

    replaced = repository.replace(PropertyType.HOTEL, ("a", "b"), expected_version=1, history=NO_HISTORY)

    assert (replaced.sector_ids, replaced.version) == (("a", "b"), 2)
    assert repository.get(PropertyType.HOTEL) == replaced


def test_SubstituirComVersaoDesatualizadaFalhaENadaMuda() -> None:
    repository = InMemoryPropertyTypeSectorRepository()
    repository.replace(PropertyType.HOTEL, ("a",), expected_version=1, history=NO_HISTORY)

    with pytest.raises(PreconditionFailedError):
        repository.replace(PropertyType.HOTEL, ("b",), expected_version=1, history=NO_HISTORY)

    assert repository.get(PropertyType.HOTEL).sector_ids == ("a",)


def test_CadaTipoTemASuaListaEASuaVersao() -> None:
    repository = InMemoryPropertyTypeSectorRepository()
    repository.replace(PropertyType.HOTEL, ("a",), expected_version=1, history=NO_HISTORY)

    assert repository.get(PropertyType.HEADQUARTERS).version == 1
    assert repository.get(PropertyType.HEADQUARTERS).sector_ids == ()


def test_RepetidosViramConjunto() -> None:
    repository = InMemoryPropertyTypeSectorRepository()

    replaced = repository.replace(PropertyType.HOTEL, ("a", "a", "b"), expected_version=1, history=NO_HISTORY)

    assert replaced.sector_ids == ("a", "b")


def test_PresencaDoSetorSaiDosTiposAosQuaisEleEstaVinculado() -> None:
    repository = InMemoryPropertyTypeSectorRepository()
    repository.replace(PropertyType.HOTEL, ("a", "b"), expected_version=1, history=NO_HISTORY)
    repository.replace(PropertyType.HEADQUARTERS, ("b",), expected_version=1, history=NO_HISTORY)

    assert repository.types_of_sector("a") == (PropertyType.HOTEL,)
    assert set(repository.types_of_sector("b")) == {PropertyType.HOTEL, PropertyType.HEADQUARTERS}


def test_RetiradoOUltimoVinculoOTipoSaiDaPresenca() -> None:
    repository = InMemoryPropertyTypeSectorRepository()
    repository.replace(PropertyType.HOTEL, ("a",), expected_version=1, history=NO_HISTORY)
    repository.replace(PropertyType.HOTEL, (), expected_version=2, history=NO_HISTORY)

    assert repository.types_of_sector("a") == ()


def test_SetorSemVinculoAlgumTemPresencaVaziaENaoErro() -> None:
    assert InMemoryPropertyTypeSectorRepository().types_of_sector("qualquer") == ()


def test_DuasSubstituicoesSimultaneasDaMesmaVersaoSoUmaPassa() -> None:
    repository = InMemoryPropertyTypeSectorRepository()
    barrier = Barrier(8)

    def write(number: int) -> str:
        barrier.wait()
        try:
            repository.replace(PropertyType.HOTEL, (f"s{number}",), expected_version=1, history=NO_HISTORY)
        except PreconditionFailedError:
            return "412"
        return "ok"

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(write, range(8)))

    assert results.count("ok") == 1
    assert results.count("412") == 7
    assert repository.get(PropertyType.HOTEL).version == 2


def test_CatalogoEmMemoriaDevolveSoOsQueExistem() -> None:
    catalog = InMemorySectorCatalog([SectorRef("a", "Recepção"), SectorRef("b", "Financeiro")])

    found = catalog.find_by_ids(["a", "x"])

    assert found == {"a": SectorRef("a", "Recepção")}


def test_InspetorPadraoNaoBloqueiaRetirada() -> None:
    links = NoPropertyTypeSectorInspector().inspect_removal(PropertyType.HOTEL, ["a"])

    assert links == SectorRemovalLinks()


def test_ComOCadastroDeSetoresAGravacaoRecusaSetorInativoOuInexistente() -> None:
    """TASK-ORG-015: a substituicao confere de novo os setores, sob a trava dos setores."""

    ativo = Sector.new("ativo", "Recepção", SectorType.OPERATIONAL, NOW, code="SET-ativo")
    inativo = Sector.new("inativo", "Financeiro", SectorType.ADMINISTRATIVE, NOW, code="SET-inativo").inactivated(NOW)
    repository = InMemoryPropertyTypeSectorRepository(InMemorySectorRepository([ativo, inativo]))

    for sector_ids in (("ativo", "inativo"), ("ativo", "nao-existe")):
        with pytest.raises(UnknownSectorsError):
            repository.replace(PropertyType.HOTEL, sector_ids, expected_version=1, history=NO_HISTORY)

    assert repository.get(PropertyType.HOTEL).sector_ids == ()
    assert repository.replace(PropertyType.HOTEL, ("ativo",), 1, NO_HISTORY).sector_ids == ("ativo",)


def test_VinculoSimultaneoEsperaAInativacaoEEncontraOSetorInativo() -> None:
    """TASK-ORG-015: enquanto a inativacao confere os vinculos, o vinculo por tipo espera.

    Sem a trava compartilhada, o vinculo gravaria durante a conferencia e o setor ficaria
    inativo e vinculado.
    """

    setor = Sector.new("recepcao", "Recepção", SectorType.OPERATIONAL, NOW, code="SET-recepcao")
    sectors = InMemorySectorRepository([setor])
    repository = InMemoryPropertyTypeSectorRepository(sectors)
    resultado: list[str] = []

    def vincular() -> None:
        try:
            repository.replace(PropertyType.HOTEL, ("recepcao",), expected_version=1, history=NO_HISTORY)
            resultado.append("vinculado")
        except UnknownSectorsError:
            resultado.append("recusado")

    vinculo = Thread(target=vincular)

    def conferir_vinculos() -> None:
        vinculo.start()
        vinculo.join(timeout=0.2)
        assert vinculo.is_alive()
        assert repository.types_of_sector("recepcao") == ()

    sectors.inactivate(setor.inactivated(NOW), NO_HISTORY, before_commit=conferir_vinculos)
    vinculo.join()

    assert resultado == ["recusado"]
    assert repository.types_of_sector("recepcao") == ()
