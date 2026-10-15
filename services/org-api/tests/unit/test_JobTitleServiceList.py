"""Testes da listagem do catalogo de cargos (TASK-ORG-004, ADR-020, RN-ORG-167 e RN-ORG-168)."""

from __future__ import annotations

import pytest
from job_title_fixtures import (
    ADMIN,
    build_job_title_context,
    make_job_title,
    principal_with,
)

from org_api.application.errors import PermissionDeniedError
from org_api.application.ports.job_title_repository import JobTitleSortBy
from org_api.domain.job_title import JobTitleStatus
from org_api.domain.permissions import JOB_TITLES_CREATE, JOB_TITLES_READ


def _context_with(*names: str):
    ctx = build_job_title_context()
    for number, name in enumerate(names, start=1):
        ctx.repository.save(make_job_title(number, name=name))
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
    ctx.repository.save(make_job_title(2, name="Inativo", status=JobTitleStatus.INACTIVE))

    result = ctx.service.list(ADMIN, page=1, page_size=20)

    assert [item.name for item in result.items] == ["Ativo"]


def test_FiltroInativoDevolveSomenteOsInativos() -> None:
    ctx = _context_with("Ativo")
    ctx.repository.save(make_job_title(2, name="Inativo", status=JobTitleStatus.INACTIVE))

    result = ctx.service.list(ADMIN, page=1, page_size=20, status=JobTitleStatus.INACTIVE)

    assert [item.name for item in result.items] == ["Inativo"]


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
