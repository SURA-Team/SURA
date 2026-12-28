"""Inativacao do setor com a retirada dos cargos, num PostgreSQL de verdade (SPEC-010, T050).

Cenario 3.1, D1 e D8. Rodam so quando ORG_TEST_POSTGRES_URL aponta para um banco vazio e
descartavel.
"""

from __future__ import annotations

import os

import pytest
from postgres_structure_support import ADMIN, Structure, run_during

from org_api.application.errors import DependencyUnavailableError
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.ports.invitation_canceller import InvitationCancellationError
from org_api.domain.sector import SectorAlreadyInactiveError

pytestmark = pytest.mark.skipif(
    not os.environ.get("ORG_TEST_POSTGRES_URL"),
    reason="Defina ORG_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


@pytest.fixture
def listed(structure: Structure) -> Structure:
    """`s-1`, que pode ser inativado, com os cargos `c-1` e `c-3` na lista."""

    structure.sector_job_titles.replace("s-1", ("c-1", "c-3"), expected_version=1, history=NO_HISTORY)

    return structure


def _inactivate(structure: Structure) -> object:
    return structure.sector_service.inactivate(ADMIN, "s-1", expected_version=1)


def _list(structure: Structure, sector_id: str) -> tuple[tuple[str, ...], int]:
    current = structure.sector_job_titles.get(sector_id)

    return current.job_title_ids, current.version


def _is_active(structure: Structure) -> bool:
    sector = structure.sectors.get_by_id("s-1")
    assert sector is not None

    return sector.is_active


def test_Cenario31_AListaEEsvaziadaJuntoComAInativacao(listed: Structure) -> None:
    seen: list[object] = []
    listed.canceller.during = lambda: seen.append((_is_active(listed), _list(listed, "s-1")))

    _inactivate(listed)

    # Durante o cancelamento, nada foi confirmado ainda.
    assert seen == [(True, (("c-1", "c-3"), 2))]
    assert not _is_active(listed)
    assert _list(listed, "s-1") == ((), 3)
    assert _list(listed, "s-2") == (("c-1", "c-2"), 2)
    assert all(listed.job_titles.get_by_id(item).is_active for item in ("c-1", "c-3"))  # type: ignore[union-attr]
    assert listed.audit.list_events()[-1].metadata["removedJobTitlesCount"] == 2


def test_SetorSemLinhaDeVersaoPassaAVersaoDois(structure: Structure) -> None:
    _inactivate(structure)

    assert _list(structure, "s-1") == ((), 2)


def test_SemOCancelamentoAListaVoltaJuntoComOSetor(listed: Structure) -> None:
    listed.canceller.error = InvitationCancellationError(status_code=503)

    with pytest.raises(DependencyUnavailableError):
        _inactivate(listed)

    assert _is_active(listed)
    assert _list(listed, "s-1") == (("c-1", "c-3"), 2)


def test_ASubstituicaoDaListaQueEsperavaEncontraOSetorInativo(listed: Structure) -> None:
    second = run_during(
        listed,
        lambda: _inactivate(listed),
        lambda: listed.list_service.replace(ADMIN, "s-1", ["c-1", "c-2"], 2),
    )

    assert isinstance(second.exception(), SectorAlreadyInactiveError)
    assert _list(listed, "s-1") == ((), 3)


def test_AInativacaoQueEsperavaASubstituicaoEsvaziaAListaNova(listed: Structure) -> None:
    second = run_during(
        listed,
        lambda: listed.list_service.replace(ADMIN, "s-1", ["c-2"], 2),
        lambda: _inactivate(listed),
    )

    assert second.exception() is None
    assert not _is_active(listed)
    assert _list(listed, "s-1") == ((), 4)
    assert listed.audit.list_events()[-1].metadata["removedJobTitlesCount"] == 1


def test_APrimeiraSubstituicaoEAInativacaoNaoDisputamALinhaDeVersao(structure: Structure) -> None:
    """Nenhuma das duas encontra a linha de versao: a trava do setor as ordena."""

    second = run_during(
        structure,
        lambda: _inactivate(structure),
        lambda: structure.list_service.replace(ADMIN, "s-1", ["c-1"], 1),
    )

    assert isinstance(second.exception(), SectorAlreadyInactiveError)
    assert _list(structure, "s-1") == ((), 2)


def test_AInativacaoDoSetorNaoEsperaADoCargoDaLista(listed: Structure) -> None:
    """Retirar o cargo da lista nao bloqueia o cargo, entao as duas nao se esperam."""

    def during() -> None:
        listed.canceller.during = None
        listed.job_title_service.inactivate(ADMIN, "c-3")

    listed.canceller.during = during
    _inactivate(listed)

    assert not _is_active(listed)
    assert not listed.job_titles.get_by_id("c-3").is_active  # type: ignore[union-attr]
