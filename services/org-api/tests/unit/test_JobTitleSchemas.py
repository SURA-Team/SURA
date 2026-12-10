"""Schemas HTTP do catalogo de cargos (ADR-010 e ADR-011)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from org_api.api.schemas.job_title import JobTitleInput, JobTitleListQuery, SortOrder
from org_api.application.ports.job_title_repository import JobTitleSortBy
from org_api.domain.job_title import JobTitleData
from org_api.domain.status_filter import StatusFilter


def test_EntradaMinimaTemSoONome() -> None:
    assert JobTitleInput.model_validate({"name": "Recepcionista"}).to_domain() == JobTitleData(
        name="Recepcionista", description=None
    )


def test_NomeEDescricaoSaoAparados() -> None:
    body = JobTitleInput.model_validate({"name": "  Recepcionista ", "description": " Atende. "})

    assert body.to_domain() == JobTitleData(name="Recepcionista", description="Atende.")


def test_DescricaoVaziaViraNula() -> None:
    assert JobTitleInput.model_validate({"name": "A", "description": "   "}).description is None


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"name": ""},
        {"name": "   "},
        {"name": "x" * 256},
        {"name": "A", "code": "CAR-0001"},
        {"name": "A", "status": "inactive"},
        {"name": "A", "roleIds": []},
        {"name": 10},
    ],
)
def test_EntradaInvalidaOuComCampoExtraERecusada(body: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        JobTitleInput.model_validate(body)


def test_ConsultaPadraoPaginaPorNomeAscendente() -> None:
    query = JobTitleListQuery.model_validate({})

    assert (query.page, query.pageSize) == (1, 20)
    assert query.sortBy is JobTitleSortBy.NAME
    assert query.sortOrder is SortOrder.ASC
    assert query.status is None
    assert query.search is None


def test_ConsultaAceitaTodosOsParametrosDoContrato() -> None:
    query = JobTitleListQuery.model_validate(
        {
            "page": "2",
            "pageSize": "50",
            "sortBy": "createdAt",
            "sortOrder": "desc",
            "status": "inactive",
            "search": "rece",
            "sectorType": "operational",
        }
    )

    assert (query.page, query.pageSize) == (2, 50)
    assert query.sortBy is JobTitleSortBy.CREATED_AT
    assert query.sortOrder is SortOrder.DESC
    assert query.status is StatusFilter.INACTIVE


def test_ConsultaAceitaStatusAll() -> None:
    """`all` e a opcao "Todas" do filtro de situacao (SPEC-007, D1; DEC-012)."""

    assert JobTitleListQuery.model_validate({"status": "all"}).status is StatusFilter.ALL


@pytest.mark.parametrize(
    "params",
    [
        {"page": "0"},
        {"pageSize": "0"},
        {"pageSize": "101"},
        {"sortBy": "code"},
        {"sortOrder": "up"},
        {"status": "todos"},
        {"sectorType": "hotel"},
        {"orderBy": "name"},
    ],
)
def test_ConsultaInvalidaOuComParametroDesconhecidoERecusada(params: dict[str, str]) -> None:
    with pytest.raises(ValidationError):
        JobTitleListQuery.model_validate(params)
