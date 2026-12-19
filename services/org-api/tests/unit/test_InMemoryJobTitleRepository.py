"""Testes do repositorio em memoria de cargos (TASK-ORG-004)."""

from __future__ import annotations

import pytest
from job_title_fixtures import BASE_TIME, make_job_title

from org_api.application.errors import JobTitleAlreadyExistsError, JobTitleNotFoundError
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.ports.job_title_repository import JobTitleQuery, JobTitleSortBy
from org_api.domain.job_title import JobTitleData, JobTitleStatus
from org_api.infrastructure.repositories import InMemoryJobTitleRepository


def _query(
    statuses: frozenset[JobTitleStatus] = frozenset({JobTitleStatus.ACTIVE}),
    search: str | None = None,
    sort_by: JobTitleSortBy = JobTitleSortBy.NAME,
    descending: bool = False,
    offset: int = 0,
    limit: int = 20,
) -> JobTitleQuery:
    return JobTitleQuery(
        statuses=statuses,
        search=search,
        sort_by=sort_by,
        descending=descending,
        offset=offset,
        limit=limit,
    )


def test_SalvaEConsultaPorIdentificadorENomeNormalizado() -> None:
    repository = InMemoryJobTitleRepository()
    job_title = make_job_title(1, name="Recepcionista")

    repository.save(job_title, NO_HISTORY)

    assert repository.get_by_id("job-title-1") == job_title
    assert repository.get_by_name_key("recepcionista") == job_title
    assert repository.get_by_id("inexistente") is None
    assert repository.get_by_name_key("inexistente") is None


def test_NomeDeOutroCargoComOutraCaixaOuAcentoERecusado() -> None:
    repository = InMemoryJobTitleRepository([make_job_title(1, name="Recepcionista")])

    with pytest.raises(JobTitleAlreadyExistsError):
        repository.save(make_job_title(2, name="RECEPCIONÍSTA"), NO_HISTORY)


def test_CargoPodeSerSalvoDeNovoComOMesmoNome() -> None:
    repository = InMemoryJobTitleRepository([make_job_title(1, name="Recepcionista")])
    edited = make_job_title(1, name="Recepcionista", description="Nova descrição")

    repository.save(edited, NO_HISTORY)

    assert repository.get_by_id("job-title-1") == edited


def test_ListagemOrdenaPorNomeSemDiferenciarCaixa() -> None:
    repository = InMemoryJobTitleRepository(
        [
            make_job_title(1, name="camareira"),
            make_job_title(2, name="Auxiliar"),
            make_job_title(3, name="Recepcionista"),
        ]
    )

    page = repository.list_page(_query())

    assert [item.name for item in page.items] == ["Auxiliar", "camareira", "Recepcionista"]
    assert page.total_items == 3


def test_ListagemOrdenaPorCriacaoEmOrdemDescendente() -> None:
    repository = InMemoryJobTitleRepository([make_job_title(n) for n in (1, 2, 3)])

    page = repository.list_page(_query(sort_by=JobTitleSortBy.CREATED_AT, descending=True))

    assert [item.job_title_id for item in page.items] == [
        "job-title-3",
        "job-title-2",
        "job-title-1",
    ]


def test_ListagemFiltraPorSituacao() -> None:
    repository = InMemoryJobTitleRepository(
        [
            make_job_title(1, name="Ativo"),
            make_job_title(2, name="Inativo", status=JobTitleStatus.INACTIVE),
        ]
    )

    active = repository.list_page(_query(statuses=frozenset({JobTitleStatus.ACTIVE})))
    inactive = repository.list_page(_query(statuses=frozenset({JobTitleStatus.INACTIVE})))
    every = repository.list_page(_query(statuses=frozenset()))

    assert [item.name for item in active.items] == ["Ativo"]
    assert [item.name for item in inactive.items] == ["Inativo"]
    # Conjunto vazio: sem filtro de situacao (`status=all`, SPEC-007, D1).
    assert ([item.name for item in every.items], every.total_items) == (["Ativo", "Inativo"], 2)


def test_BuscaPorTrechoDoNomeSemDiferenciarCaixa() -> None:
    repository = InMemoryJobTitleRepository(
        [
            make_job_title(1, name="Recepcionista"),
            make_job_title(2, name="Gerente de Recepção"),
            make_job_title(3, name="Camareira"),
        ]
    )

    page = repository.list_page(_query(search="RECEP"))

    assert [item.name for item in page.items] == ["Gerente de Recepção", "Recepcionista"]
    assert page.total_items == 2


def test_PaginacaoDevolveAFatiaEOTotalSemCorte() -> None:
    repository = InMemoryJobTitleRepository(
        [make_job_title(n, name=f"Cargo {n:02d}") for n in range(1, 6)]
    )

    page = repository.list_page(_query(offset=2, limit=2))

    assert [item.name for item in page.items] == ["Cargo 03", "Cargo 04"]
    assert page.total_items == 5


def test_ExcluirRemoveOCargoELiberaONome() -> None:
    repository = InMemoryJobTitleRepository([make_job_title(1, name="Recepcionista")])

    repository.delete("job-title-1", updated_at=BASE_TIME, history=NO_HISTORY)
    repository.save(make_job_title(2, name="Recepcionista"), NO_HISTORY)

    assert repository.get_by_id("job-title-1") is None
    assert repository.get_by_id("job-title-2") is not None


def test_ExcluirCargoInexistenteERecusado() -> None:
    with pytest.raises(JobTitleNotFoundError):
        InMemoryJobTitleRepository().delete("inexistente", updated_at=BASE_TIME, history=NO_HISTORY)


def test_DadosDoCargoNaoMudamAoSalvarOutroCargo() -> None:
    repository = InMemoryJobTitleRepository([make_job_title(1, name="A", description="x")])

    repository.save(make_job_title(2, name="B"), NO_HISTORY)

    assert repository.get_by_id("job-title-1").data == JobTitleData(name="A", description="x")


def test_BuscaVariosCargosDeixaDeForaOsQueNaoExistem() -> None:
    repository = InMemoryJobTitleRepository()
    job_title = make_job_title(1)
    repository.save(job_title, NO_HISTORY)

    assert repository.get_by_ids((job_title.job_title_id, "nao-existe")) == {
        job_title.job_title_id: job_title
    }
