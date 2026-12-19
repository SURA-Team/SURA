"""Testes da listagem do catalogo de cargos (TASK-ORG-004, ADR-020, RN-ORG-167 e RN-ORG-168)."""

from __future__ import annotations

import pytest
from history_support import history_recorder
from invitation_cancellation_support import build_cancellations
from job_title_fixtures import (
    ADMIN,
    build_job_title_context,
    make_job_title,
    principal_with,
)

from org_api.application.errors import PermissionDeniedError
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.job_title_service import JobTitleService
from org_api.application.ports.job_title_repository import JobTitleSortBy
from org_api.domain.job_title import JobTitleStatus
from org_api.domain.permissions import JOB_TITLES_CREATE, JOB_TITLES_READ
from org_api.domain.sector import SectorType
from org_api.domain.status_filter import StatusFilter


def _context_with(*names: str):
    ctx = build_job_title_context()
    for number, name in enumerate(names, start=1):
        ctx.repository.save(make_job_title(number, name=name), NO_HISTORY)
    return ctx


def test_ListagemOrdenaPorNomeAscendentePorPadrao() -> None:
    ctx = _context_with("Recepcionista", "Auxiliar", "Camareira")

    result = ctx.service.list(ADMIN, page=1, page_size=20)

    assert [item.name for item in result.items] == ["Auxiliar", "Camareira", "Recepcionista"]
    assert (result.page, result.page_size, result.total_items, result.total_pages) == (
        1,
        20,
        3,
        1,
    )


def test_ListagemPaginaPorNumeroETamanho() -> None:
    ctx = _context_with(*[f"Cargo {n:02d}" for n in range(1, 6)])

    result = ctx.service.list(ADMIN, page=2, page_size=2)

    assert [item.name for item in result.items] == ["Cargo 03", "Cargo 04"]
    assert (result.page, result.total_items, result.total_pages) == (2, 5, 3)


def test_PaginaAlemDaUltimaDevolveAUltima() -> None:
    ctx = _context_with(*[f"Cargo {n:02d}" for n in range(1, 6)])

    result = ctx.service.list(ADMIN, page=9, page_size=2)

    assert result.page == 3
    assert [item.name for item in result.items] == ["Cargo 05"]


def test_ListagemVaziaTemZeroPaginas() -> None:
    result = build_job_title_context().service.list(ADMIN, page=1, page_size=20)

    assert result.items == ()
    assert (result.total_items, result.total_pages, result.page) == (0, 0, 1)


def test_SemFiltroDeSituacaoOsInativosNaoAparecem() -> None:
    ctx = _context_with("Ativo")
    ctx.repository.save(make_job_title(2, name="Inativo", status=JobTitleStatus.INACTIVE), NO_HISTORY)

    result = ctx.service.list(ADMIN, page=1, page_size=20)

    assert [item.name for item in result.items] == ["Ativo"]


def test_FiltroInativoDevolveSomenteOsInativos() -> None:
    ctx = _context_with("Ativo")
    ctx.repository.save(make_job_title(2, name="Inativo", status=JobTitleStatus.INACTIVE), NO_HISTORY)

    result = ctx.service.list(ADMIN, page=1, page_size=20, status=StatusFilter.INACTIVE)

    assert [item.name for item in result.items] == ["Inativo"]


def test_FiltroAtivoDevolveSomenteOsAtivos() -> None:
    ctx = _context_with("Ativo")
    ctx.repository.save(make_job_title(2, name="Inativo", status=JobTitleStatus.INACTIVE), NO_HISTORY)

    result = ctx.service.list(ADMIN, page=1, page_size=20, status=StatusFilter.ACTIVE)

    assert [item.name for item in result.items] == ["Ativo"]


def test_FiltroTodasDevolveAtivosEInativos() -> None:
    """`status=all`: sem filtro de situacao, com o total dos dois (SPEC-007, D1; DEC-012)."""

    ctx = _context_with("Ativo")
    ctx.repository.save(make_job_title(2, name="Inativo", status=JobTitleStatus.INACTIVE), NO_HISTORY)

    result = ctx.service.list(ADMIN, page=1, page_size=20, status=StatusFilter.ALL)

    assert [item.name for item in result.items] == ["Ativo", "Inativo"]
    assert result.total_items == 2


def test_FiltroTodasSeSomaABuscaEAPaginaAlemDaUltima() -> None:
    ctx = _context_with("Recepcionista", "Camareira")
    ctx.repository.save(
        make_job_title(3, name="Recepcionista noturno", status=JobTitleStatus.INACTIVE),
        NO_HISTORY,
    )

    result = ctx.service.list(
        ADMIN, page=5, page_size=1, status=StatusFilter.ALL, search="recep"
    )

    # A consulta repetida da ultima pagina mantem o filtro de situacao.
    assert [item.name for item in result.items] == ["Recepcionista noturno"]
    assert (result.page, result.total_items) == (2, 2)


def test_BuscaPorTrechoDoNomeSemDiferenciarCaixa() -> None:
    ctx = _context_with("Recepcionista", "Gerente de Recepção", "Camareira")

    result = ctx.service.list(ADMIN, page=1, page_size=20, search="RECEP")

    assert [item.name for item in result.items] == ["Gerente de Recepção", "Recepcionista"]
    assert result.total_items == 2


def test_BuscaSoComEspacosEquivaleASemBusca() -> None:
    ctx = _context_with("Recepcionista", "Camareira")

    result = ctx.service.list(ADMIN, page=1, page_size=20, search="   ")

    assert result.total_items == 2


def test_OrdenacaoPorDataDeCriacaoDescendente() -> None:
    ctx = _context_with("Primeiro", "Segundo", "Terceiro")

    result = ctx.service.list(
        ADMIN, page=1, page_size=20, sort_by=JobTitleSortBy.CREATED_AT, descending=True
    )

    assert [item.name for item in result.items] == ["Terceiro", "Segundo", "Primeiro"]


def test_ListagemSemPermissaoDeLeituraRetorna403() -> None:
    with pytest.raises(PermissionDeniedError) as error:
        build_job_title_context().service.list(
            principal_with(JOB_TITLES_CREATE), page=1, page_size=20
        )

    assert error.value.required_permission == JOB_TITLES_READ


def test_PermissaoCondicionalAEscopoNaoAutorizaALeitura() -> None:
    from org_api.domain.permissions import GrantedPermission, Principal

    scoped = Principal(
        user_id="user-1", permissions=(GrantedPermission(JOB_TITLES_READ, scope="sector"),)
    )

    with pytest.raises(PermissionDeniedError):
        build_job_title_context().service.list(scoped, page=1, page_size=20)


class _FakeSectorJobTitles:
    """Cargos de cada tipo de setor, no lugar das listas dos setores (TASK-ORG-017)."""

    def __init__(self, by_type: dict[SectorType, frozenset[str]]) -> None:
        self._by_type = by_type

    def job_titles_of_sector_type(self, sector_type: SectorType) -> frozenset[str]:
        return self._by_type.get(sector_type, frozenset())


def test_CA1_FiltroSectorTypeRestringeAosCargosDosSetoresDoTipoAntesDaPaginacao() -> None:
    ctx = _context_with("Recepcionista", "Auxiliar", "Camareira")
    service = JobTitleService(
        repository=ctx.repository,
        code_sequence=ctx.sequence,
        audit_trail=ctx.audit,
        cancellations=build_cancellations(),
        history_recorder=history_recorder(),
        sector_job_titles=_FakeSectorJobTitles(
            {SectorType.OPERATIONAL: frozenset({"job-title-1", "job-title-3"})}
        ),
    )

    result = service.list(ADMIN, page=1, page_size=1, sector_type=SectorType.OPERATIONAL)

    assert [item.name for item in result.items] == ["Camareira"]
    assert (result.total_items, result.total_pages) == (2, 2)
    assert service.list(ADMIN, page=1, page_size=20, sector_type=SectorType.SUPPORT).items == ()


def test_FiltroTodasSeSomaAoSectorType() -> None:
    ctx = _context_with("Recepcionista", "Auxiliar")
    ctx.repository.save(make_job_title(3, name="Camareira", status=JobTitleStatus.INACTIVE), NO_HISTORY)
    service = JobTitleService(
        repository=ctx.repository,
        code_sequence=ctx.sequence,
        audit_trail=ctx.audit,
        cancellations=build_cancellations(),
        history_recorder=history_recorder(ctx.history_names),
        sector_job_titles=_FakeSectorJobTitles(
            {SectorType.OPERATIONAL: frozenset({"job-title-1", "job-title-3"})}
        ),
    )

    result = service.list(
        ADMIN, page=1, page_size=20, status=StatusFilter.ALL, sector_type=SectorType.OPERATIONAL
    )

    assert [item.name for item in result.items] == ["Camareira", "Recepcionista"]


def test_SemListasDeSetoresOFiltroSectorTypeNaoEncontraCargos() -> None:
    ctx = _context_with("Recepcionista")

    result = ctx.service.list(ADMIN, page=1, page_size=20, sector_type=SectorType.OPERATIONAL)

    assert (result.items, result.total_items) == ((), 0)
