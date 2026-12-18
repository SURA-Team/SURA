"""Lista de cargos do setor: dominio e repositorio em memoria (TASK-ORG-010)."""

from __future__ import annotations

import pytest

from org_api.application.errors import PreconditionFailedError
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.sector_job_titles import SectorJobTitles
from org_api.infrastructure.repositories import InMemorySectorJobTitleRepository


def test_SetorSemCargoComecaComListaVaziaNaVersaoUm() -> None:
    assert SectorJobTitles.empty("sector-1") == SectorJobTitles("sector-1", (), 1)


def test_SubstituicaoTiraRepetidosMantemAOrdemESobeAVersao() -> None:
    replaced = SectorJobTitles.empty("sector-1").replaced_by(["b", "a", "b"])

    assert (replaced.job_title_ids, replaced.version) == (("b", "a"), 2)


def test_RepositorioDevolveListaVaziaParaSetorSemVinculo() -> None:
    current = InMemorySectorJobTitleRepository().get("sector-1")

    assert (current.job_title_ids, current.version) == ((), 1)


def test_SubstituirComAVersaoAtualGravaESobeAVersao() -> None:
    repository = InMemorySectorJobTitleRepository()

    replaced = repository.replace("sector-1", ("a", "b"), expected_version=1, history=NO_HISTORY)

    assert (replaced.job_title_ids, replaced.version) == (("a", "b"), 2)
    assert repository.get("sector-1") == replaced


def test_SubstituirComVersaoDesatualizadaFalhaENadaMuda() -> None:
    repository = InMemorySectorJobTitleRepository()
    repository.replace("sector-1", ("a",), expected_version=1, history=NO_HISTORY)

    with pytest.raises(PreconditionFailedError):
        repository.replace("sector-1", ("b",), expected_version=1, history=NO_HISTORY)

    assert repository.get("sector-1").job_title_ids == ("a",)


def test_MesmoCargoPodeConstarDaListaDeDoisSetores() -> None:
    repository = InMemorySectorJobTitleRepository()
    repository.replace("sector-1", ("a",), expected_version=1, history=NO_HISTORY)
    repository.replace("sector-2", ("a", "b"), expected_version=1, history=NO_HISTORY)

    assert repository.sectors_listing("a") == ("sector-1", "sector-2")
    assert repository.sectors_listing("b") == ("sector-2",)
    assert repository.sectors_listing("c") == ()
