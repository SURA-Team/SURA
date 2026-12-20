"""Arvore de cargos nos repositorios em memoria e SQL (TASK-ORG-057, ADR-030).

O repositorio SQL roda em SQLite em memoria, como `test_PostgresJobTitleRepository`; a
trava de transacao do PostgreSQL fica para o teste de integracao.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import timedelta

import pytest
from job_title_fixtures import BASE_TIME, make_job_title
from sqlalchemy.pool import StaticPool

from org_api.application.errors import (
    InvalidJobTitleParentError,
    JobTitleHierarchyCycleError,
    JobTitleNotFoundError,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.job_title import JobTitleStatus
from org_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    InMemoryJobTitleRepository,
    PostgresJobTitleRepository,
)

LATER = BASE_TIME + timedelta(days=1)


def _sql_repository() -> PostgresJobTitleRepository:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return PostgresJobTitleRepository(create_session_factory(engine))


REPOSITORIES: dict[str, Callable[[], object]] = {
    "memoria": InMemoryJobTitleRepository,
    "sql": _sql_repository,
}


@pytest.fixture(params=sorted(REPOSITORIES))
def repository(request: pytest.FixtureRequest):  # type: ignore[no-untyped-def]
    repo = REPOSITORIES[request.param]()
    for number in range(1, 6):
        repo.save(make_job_title(number), NO_HISTORY)
    return repo


def _tree(repository, links: dict[int, int | None]) -> None:  # type: ignore[no-untyped-def]
    for child, parent in links.items():
        repository.update_parent(
            f"job-title-{child}",
            f"job-title-{parent}" if parent is not None else None,
            updated_at=LATER, history=NO_HISTORY,
        )


def test_DescendentesEmQualquerNivelSemOProprio(repository) -> None:  # type: ignore[no-untyped-def]
    _tree(repository, {2: 1, 3: 2, 4: 1})

    assert repository.descendant_ids("job-title-1") == {"job-title-2", "job-title-3", "job-title-4"}
    assert repository.descendant_ids("job-title-2") == {"job-title-3"}
    assert repository.descendant_ids("job-title-3") == frozenset()


def test_CargosDiretamenteAbaixoIncluemOsInativos(repository) -> None:  # type: ignore[no-untyped-def]
    # SPEC-010, D7: so o primeiro nivel muda de superior.
    _tree(repository, {2: 1, 3: 2, 4: 1})
    repository.save(repository.get_by_id("job-title-4").inactivate(updated_at=LATER), NO_HISTORY)

    assert repository.child_ids("job-title-1") == {"job-title-2", "job-title-4"}
    assert repository.child_ids("job-title-3") == frozenset()
    assert repository.child_ids("job-title-inexistente") == frozenset()


def test_CargoInexistenteNaoTemDescendentes(repository) -> None:  # type: ignore[no-untyped-def]
    assert repository.descendant_ids("job-title-inexistente") == frozenset()


def test_DescendentesIncluemOsInativos(repository) -> None:  # type: ignore[no-untyped-def]
    _tree(repository, {2: 1})
    repository.save(repository.get_by_id("job-title-2").inactivate(updated_at=LATER), NO_HISTORY)

    assert repository.descendant_ids("job-title-1") == {"job-title-2"}


def test_UpdateParentGravaOSuperiorEADataSemMudarORestante(repository) -> None:  # type: ignore[no-untyped-def]
    before = repository.get_by_id("job-title-2")

    updated = repository.update_parent("job-title-2", "job-title-1", updated_at=LATER, history=NO_HISTORY)

    assert updated == replace(before, parent_job_title_id="job-title-1", updated_at=LATER)
    assert repository.get_by_id("job-title-2") == updated


def test_UpdateParentComNoneVoltaAoTopo(repository) -> None:  # type: ignore[no-untyped-def]
    _tree(repository, {2: 1})

    updated = repository.update_parent("job-title-2", None, updated_at=LATER, history=NO_HISTORY)

    assert updated.parent_job_title_id is None
    assert repository.descendant_ids("job-title-1") == frozenset()


def test_UpdateParentRecusaCicloSemGravar(repository) -> None:  # type: ignore[no-untyped-def]
    _tree(repository, {2: 1, 3: 2})

    with pytest.raises(JobTitleHierarchyCycleError):
        repository.update_parent("job-title-1", "job-title-3", updated_at=LATER, history=NO_HISTORY)

    assert repository.get_by_id("job-title-1").parent_job_title_id is None


def test_UpdateParentDeCargoInexistenteRecusa(repository) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(JobTitleNotFoundError):
        repository.update_parent("job-title-inexistente", None, updated_at=LATER, history=NO_HISTORY)


def test_CicloGravadoForaDoServicoNaoTravaAConsulta(repository) -> None:  # type: ignore[no-untyped-def]
    # O `save` nao confere ciclo: simula um dado antigo ou corrompido.
    repository.save(replace(repository.get_by_id("job-title-1"), parent_job_title_id="job-title-2"), NO_HISTORY)
    repository.save(replace(repository.get_by_id("job-title-2"), parent_job_title_id="job-title-1"), NO_HISTORY)

    assert repository.descendant_ids("job-title-1") == {"job-title-2"}


def test_SuperiorInativoOuInexistenteERecusadoNaGravacao(repository) -> None:  # type: ignore[no-untyped-def]
    """O servico ja conferiu, mas o superior pode ter mudado durante a espera pela trava."""

    repository.save(make_job_title(1, status=JobTitleStatus.INACTIVE), NO_HISTORY)

    for parent_id in ("job-title-1", "job-title-inexistente"):
        with pytest.raises(InvalidJobTitleParentError):
            repository.update_parent("job-title-2", parent_id, updated_at=LATER, history=NO_HISTORY)

    assert repository.get_by_id("job-title-2").parent_job_title_id is None
