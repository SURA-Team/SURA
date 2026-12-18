"""Repositorio em memoria dos cargos por setor (TASK-ORG-010)."""

from __future__ import annotations

from datetime import UTC, datetime
from threading import Thread

import pytest

from org_api.application.errors import PreconditionFailedError, UnknownJobTitlesError
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.job_title import JobTitle, JobTitleData
from org_api.domain.sector import Sector, SectorAlreadyInactiveError, SectorType
from org_api.infrastructure.repositories import (
    InMemoryJobTitleRepository,
    InMemorySectorJobTitleRepository,
    InMemorySectorRepository,
)

NOW = datetime(2026, 10, 21, 12, 0, tzinfo=UTC)


def _job_titles() -> InMemoryJobTitleRepository:
    """Cargos a ativo e x inativo."""

    job_titles = InMemoryJobTitleRepository()
    for number, job_title_id in enumerate(("a", "x"), start=1):
        job_titles.save(
            JobTitle.new(job_title_id, f"CAR-{number:04d}", JobTitleData(name=job_title_id), NOW), NO_HISTORY
        )
    job_titles.save(job_titles.get_by_id("x").inactivate(NOW), NO_HISTORY)

    return job_titles


def test_SetorSemCargosDevolveListaVaziaNaVersaoUm() -> None:
    current = InMemorySectorJobTitleRepository().get("recepcao")

    assert (current.job_title_ids, current.version) == ((), 1)


def test_VersaoDesatualizadaRetorna412() -> None:
    repository = InMemorySectorJobTitleRepository()
    repository.replace("recepcao", ("a",), expected_version=1, history=NO_HISTORY)

    with pytest.raises(PreconditionFailedError):
        repository.replace("recepcao", (), expected_version=1, history=NO_HISTORY)


def test_ComOCadastroDeSetoresAGravacaoRecusaSetorInativoOuInexistente() -> None:
    inativo = Sector.new("inativo", "Recepção", SectorType.OPERATIONAL, NOW, code="SET-inativo").inactivated(NOW)
    repository = InMemorySectorJobTitleRepository(InMemorySectorRepository([inativo]))

    with pytest.raises(SectorAlreadyInactiveError):
        repository.replace("inativo", ("a",), expected_version=1, history=NO_HISTORY)
    with pytest.raises(SectorAlreadyInactiveError):
        repository.replace("inexistente", ("a",), expected_version=1, history=NO_HISTORY)

    assert repository.get("inativo").version == 1


def test_ComOCatalogoDeCargosAGravacaoRecusaCargoInexistenteOuInativoNovo() -> None:
    repository = InMemorySectorJobTitleRepository(job_titles=_job_titles())

    with pytest.raises(UnknownJobTitlesError):
        repository.replace("recepcao", ("inexistente",), expected_version=1, history=NO_HISTORY)
    with pytest.raises(UnknownJobTitlesError):
        repository.replace("recepcao", ("x",), expected_version=1, history=NO_HISTORY)

    assert repository.get("recepcao").version == 1


def test_CargoInativadoDepoisDeEntrarNaListaPodeContinuarNela() -> None:
    job_titles = InMemoryJobTitleRepository()
    job_titles.save(JobTitle.new("a", "CAR-0001", JobTitleData(name="a"), NOW), NO_HISTORY)
    repository = InMemorySectorJobTitleRepository(job_titles=job_titles)
    repository.replace("recepcao", ("a",), expected_version=1, history=NO_HISTORY)
    job_titles.save(job_titles.get_by_id("a").inactivate(NOW), NO_HISTORY)

    replaced = repository.replace("recepcao", ("a",), expected_version=2, history=NO_HISTORY)

    assert (replaced.job_title_ids, replaced.version) == (("a",), 3)


def test_VinculoSimultaneoEsperaAInativacaoEEncontraOSetorInativo() -> None:
    """Enquanto a inativacao grava, a substituicao da lista de cargos espera.

    Sem a trava compartilhada, a lista gravaria durante a inativacao e o setor ficaria
    inativo com cargos novos.
    """

    setor = Sector.new("recepcao", "Recepção", SectorType.OPERATIONAL, NOW, code="SET-recepcao")
    sectors = InMemorySectorRepository([setor])
    repository = InMemorySectorJobTitleRepository(sectors, _job_titles())
    resultado: list[str] = []

    def vincular() -> None:
        try:
            repository.replace("recepcao", ("a",), expected_version=1, history=NO_HISTORY)
            resultado.append("vinculado")
        except SectorAlreadyInactiveError:
            resultado.append("recusado")

    vinculo = Thread(target=vincular)

    def durante_a_inativacao() -> None:
        vinculo.start()
        vinculo.join(timeout=0.2)
        assert vinculo.is_alive()
        assert repository.get("recepcao").job_title_ids == ()

    sectors.inactivate(setor.inactivated(NOW), NO_HISTORY, before_commit=durante_a_inativacao)
    vinculo.join()

    assert resultado == ["recusado"]
    assert repository.get("recepcao").job_title_ids == ()


def test_CargosDoTipoDeSetorSaoOsDosSetoresAtivosDoTipo() -> None:
    """Base do filtro `sectorType` (TASK-ORG-017): setor inativo nao conta."""

    sectors = InMemorySectorRepository(
        [
            Sector.new("op", "Recepcao", SectorType.OPERATIONAL, NOW, code="SET-op"),
            Sector.new("adm", "Financeiro", SectorType.ADMINISTRATIVE, NOW, code="SET-adm"),
        ]
    )
    repository = InMemorySectorJobTitleRepository(sectors, _job_titles())
    repository.replace("op", ("a",), expected_version=1, history=NO_HISTORY)
    repository.replace("adm", ("a",), expected_version=1, history=NO_HISTORY)

    assert repository.job_titles_of_sector_type(SectorType.OPERATIONAL) == {"a"}
    assert repository.job_titles_of_sector_type(SectorType.ADMINISTRATIVE) == {"a"}
    assert repository.job_titles_of_sector_type(SectorType.SUPPORT) == frozenset()

    sectors.save(sectors.get_by_id("adm").inactivated(NOW), NO_HISTORY)

    assert repository.job_titles_of_sector_type(SectorType.ADMINISTRATIVE) == frozenset()


def test_SemORepositorioDeSetoresNenhumCargoTemTipo() -> None:
    repository = InMemorySectorJobTitleRepository()
    repository.replace("op", ("a",), expected_version=1, history=NO_HISTORY)

    assert repository.job_titles_of_sector_type(SectorType.OPERATIONAL) == frozenset()
