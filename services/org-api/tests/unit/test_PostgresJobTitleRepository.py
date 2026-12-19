"""Repositorio SQL de cargos, exercitado em SQLite em memoria (TASK-ORG-004)."""

from __future__ import annotations

import pytest
from job_title_fixtures import BASE_TIME, make_job_title
from sqlalchemy.pool import StaticPool

from org_api.application.errors import JobTitleAlreadyExistsError, JobTitleNotFoundError
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.ports.job_title_repository import JobTitleQuery, JobTitleSortBy
from org_api.domain.job_title import JobTitleStatus
from org_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import PostgresJobTitleRepository


def _repository() -> PostgresJobTitleRepository:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return PostgresJobTitleRepository(create_session_factory(engine))


def _query(**overrides: object) -> JobTitleQuery:
    values: dict[str, object] = {
        "statuses": frozenset({JobTitleStatus.ACTIVE}),
        "search": None,
        "sort_by": JobTitleSortBy.NAME,
        "descending": False,
        "offset": 0,
        "limit": 20,
    }
    values.update(overrides)
    return JobTitleQuery(**values)  # type: ignore[arg-type]


def test_SalvaEConsultaPorIdentificadorENomeNormalizado() -> None:
    repository = _repository()
    job_title = make_job_title(1, name="Recepcionista", description="Atende.")

    repository.save(job_title, NO_HISTORY)

    assert repository.get_by_id("job-title-1") == job_title
    assert repository.get_by_name_key("recepcionista") == job_title
    assert repository.get_by_id("inexistente") is None
    assert repository.get_by_name_key("inexistente") is None


def test_SalvarDeNovoAtualizaOCargoEMantemOCodigo() -> None:
    repository = _repository()
    repository.save(make_job_title(1, name="Recepcionista"), NO_HISTORY)

    edited = make_job_title(1, name="Concierge", description="Nova.").inactivate()
    repository.save(edited, NO_HISTORY)

    stored = repository.get_by_id("job-title-1")
    assert stored == edited
    assert stored.code == "CAR-0001"


def test_NomeComOutraCaixaOuAcentoDeOutroCargoERecusadoPelaRestricaoDoBanco() -> None:
    repository = _repository()
    repository.save(make_job_title(1, name="Recepcionista"), NO_HISTORY)

    with pytest.raises(JobTitleAlreadyExistsError):
        repository.save(make_job_title(2, name="RECEPCIONÍSTA"), NO_HISTORY)

    assert repository.get_by_id("job-title-2") is None


def test_ListagemOrdenaPorNomeFiltraSituacaoEPagina() -> None:
    repository = _repository()
    for number, name in enumerate(["camareira", "Auxiliar", "Recepcionista", "Zelador"], start=1):
        repository.save(make_job_title(number, name=name), NO_HISTORY)
    repository.save(make_job_title(5, name="Inativo", status=JobTitleStatus.INACTIVE), NO_HISTORY)

    page = repository.list_page(_query(offset=1, limit=2))
    inactive = repository.list_page(_query(statuses=frozenset({JobTitleStatus.INACTIVE})))
    every = repository.list_page(_query(statuses=frozenset(), limit=2))

    assert [item.name for item in page.items] == ["camareira", "Recepcionista"]
    assert page.total_items == 4
    assert [item.name for item in inactive.items] == ["Inativo"]
    # Conjunto vazio: sem filtro de situacao, na pagina e na contagem (SPEC-007, D1).
    assert ([item.name for item in every.items], every.total_items) == (
        ["Auxiliar", "camareira"],
        5,
    )


def test_ListagemOrdenaPorCriacaoDescendente() -> None:
    repository = _repository()
    for number in (1, 2, 3):
        repository.save(make_job_title(number), NO_HISTORY)

    page = repository.list_page(_query(sort_by=JobTitleSortBy.CREATED_AT, descending=True))

    assert [item.job_title_id for item in page.items] == [
        "job-title-3",
        "job-title-2",
        "job-title-1",
    ]


def test_BuscaPorTrechoSemDiferenciarCaixa() -> None:
    repository = _repository()
    repository.save(make_job_title(1, name="Recepcionista"), NO_HISTORY)
    repository.save(make_job_title(2, name="Gerente de Recepção"), NO_HISTORY)
    repository.save(make_job_title(3, name="Camareira"), NO_HISTORY)

    page = repository.list_page(_query(search="RECEP"))

    assert [item.name for item in page.items] == ["Gerente de Recepção", "Recepcionista"]
    assert page.total_items == 2


def test_BuscaTrataPorcentoESublinhadoComoTexto() -> None:
    repository = _repository()
    repository.save(make_job_title(1, name="Gerente 100% remoto"), NO_HISTORY)
    repository.save(make_job_title(2, name="Gerente_de_A_B"), NO_HISTORY)
    repository.save(make_job_title(3, name="Camareira"), NO_HISTORY)

    assert [item.name for item in repository.list_page(_query(search="%")).items] == [
        "Gerente 100% remoto"
    ]
    assert [item.name for item in repository.list_page(_query(search="_")).items] == [
        "Gerente_de_A_B"
    ]


def test_ExcluirRemoveOCargoELiberaONome() -> None:
    repository = _repository()
    repository.save(make_job_title(1, name="Recepcionista"), NO_HISTORY)

    repository.delete("job-title-1", updated_at=BASE_TIME, history=NO_HISTORY)
    repository.save(make_job_title(2, name="Recepcionista"), NO_HISTORY)

    assert repository.get_by_id("job-title-1") is None
    assert repository.get_by_id("job-title-2") is not None


def test_ExcluirCargoInexistenteERecusado() -> None:
    with pytest.raises(JobTitleNotFoundError):
        _repository().delete("inexistente", updated_at=BASE_TIME, history=NO_HISTORY)


def test_BuscaVariosCargosEmUmaConsultaEDeixaDeForaOsQueNaoExistem() -> None:
    repository = _repository()
    first, second = make_job_title(1), make_job_title(2)
    repository.save(first, NO_HISTORY)
    repository.save(second, NO_HISTORY)

    found = repository.get_by_ids((second.job_title_id, "nao-existe", first.job_title_id))

    assert found == {first.job_title_id: first, second.job_title_id: second}
    assert repository.get_by_ids(()) == {}


def test_GuardaEDevolveOCargoSuperior() -> None:
    # Arvore de cargos do ADR-030, lida por `getJobTitleAncestors` (TASK-USER-017).
    from dataclasses import replace

    repository = _repository()
    repository.save(make_job_title(1, name="Gerente"), NO_HISTORY)
    child = replace(make_job_title(2, name="Recepcionista"), parent_job_title_id="job-title-1")
    repository.save(child, NO_HISTORY)

    assert repository.get_by_id("job-title-2").parent_job_title_id == "job-title-1"
    assert repository.get_by_id("job-title-1").parent_job_title_id is None
