"""Heranca do cargo superior na inativacao e na exclusao (SPEC-010, cenarios 3.2 e 3.3; D7).

Os repositorios em memoria e SQL (em SQLite) seguem o mesmo comportamento; as travas do
PostgreSQL ficam para `tests/integration/test_PostgresJobTitleTree.py`.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import timedelta
from typing import Any

import pytest
from job_title_fixtures import (
    ADMIN,
    BASE_TIME,
    build_job_title_context,
    make_job_title,
)
from sqlalchemy.pool import StaticPool

from org_api.application.history_recorder import NO_HISTORY
from org_api.application.ports.job_title_repository import JobTitleRemoval
from org_api.domain.audit import AuditAction
from org_api.domain.job_title import JobTitleAlreadyActiveError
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

Remove = Callable[[Any, str], JobTitleRemoval]


def _sql_repository() -> PostgresJobTitleRepository:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    return PostgresJobTitleRepository(create_session_factory(engine))


def _build_tree(repository: Any) -> None:
    """1 > 2 > (3, 4 inativo); 3 > 5."""

    for number in range(1, 6):
        repository.save(make_job_title(number), NO_HISTORY)
    for child, parent in ((2, 1), (3, 2), (4, 2), (5, 3)):
        repository.update_parent(f"job-title-{child}", f"job-title-{parent}", updated_at=BASE_TIME, history=NO_HISTORY)
    repository.save(repository.get_by_id("job-title-4").inactivate(updated_at=BASE_TIME), NO_HISTORY)


@pytest.fixture(params=[InMemoryJobTitleRepository, _sql_repository], ids=["memoria", "sql"])
def repository(request: pytest.FixtureRequest) -> Any:
    built = request.param()
    _build_tree(built)

    return built


def _inactivate(repository: Any, job_title_id: str) -> JobTitleRemoval:
    return repository.inactivate(job_title_id, updated_at=LATER, history=NO_HISTORY, before_commit=lambda: None)


def _delete(repository: Any, job_title_id: str) -> JobTitleRemoval:
    return repository.delete(job_title_id, updated_at=LATER, history=NO_HISTORY)


@pytest.fixture(params=[_inactivate, _delete], ids=["inativar", "excluir"])
def remove(request: pytest.FixtureRequest) -> Remove:
    return request.param


def _parents(repository: Any, *numbers: int) -> list[str | None]:
    return [
        repository.get_by_id(f"job-title-{number}").parent_job_title_id for number in numbers
    ]


def test_Cenario32_OsDiretamenteAbaixoHerdamOSuperiorDoRemovido(
    repository: Any, remove: Remove
) -> None:
    """Ativos e inativos; o segundo nivel nao muda."""

    removal = remove(repository, "job-title-2")

    assert removal.relinked_job_title_ids == ("job-title-3", "job-title-4")
    assert removal.job_title.parent_job_title_id == "job-title-1"
    assert _parents(repository, 3, 4, 5) == ["job-title-1", "job-title-1", "job-title-3"]
    relinked = repository.get_by_id("job-title-3")
    assert (relinked.updated_at, relinked.is_active) == (LATER, True)
    assert not repository.get_by_id("job-title-4").is_active


def test_Cenario33_OsDiretamenteAbaixoDoTopoPassamAoTopo(repository: Any, remove: Remove) -> None:
    removal = remove(repository, "job-title-1")

    assert removal.relinked_job_title_ids == ("job-title-2",)
    assert _parents(repository, 2, 3) == [None, "job-title-2"]


def test_OCargoInativadoMantemOProprioSuperiorEFicaSemCargosAbaixo(repository: Any) -> None:
    _inactivate(repository, "job-title-2")

    assert _parents(repository, 2) == ["job-title-1"]
    assert repository.child_ids("job-title-2") == frozenset()


def test_CargoSemInferioresNaoReligaNada(repository: Any, remove: Remove) -> None:
    assert remove(repository, "job-title-5").relinked_job_title_ids == ()


def test_ARecusaAntesDaConfirmacaoMantemAArvore(repository: Any) -> None:
    def refuse() -> None:
        raise RuntimeError("recusado")

    with pytest.raises(RuntimeError):
        repository.inactivate("job-title-2", updated_at=LATER, history=NO_HISTORY, before_commit=refuse)

    assert repository.get_by_id("job-title-2").is_active
    assert _parents(repository, 3, 4) == ["job-title-2", "job-title-2"]


def test_AReativacaoUsaOSuperiorGravado(repository: Any) -> None:
    """O cargo inativo tambem foi religado, e a reativacao nao o devolve ao removido."""

    _inactivate(repository, "job-title-2")

    activated = repository.activate("job-title-4", updated_at=LATER, history=NO_HISTORY)

    assert activated == repository.get_by_id("job-title-4")
    assert (activated.is_active, activated.parent_job_title_id) == (True, "job-title-1")
    with pytest.raises(JobTitleAlreadyActiveError):
        repository.activate("job-title-4", updated_at=LATER, history=NO_HISTORY)


@pytest.mark.parametrize(
    ("operation", "action"),
    [
        ("inactivate", AuditAction.JOB_TITLE_INACTIVATED),
        ("delete", AuditAction.JOB_TITLE_DELETED),
    ],
)
@pytest.mark.parametrize(
    ("number", "relinked", "inherited"),
    [(2, ["job-title-3", "job-title-4"], "job-title-1"), (1, ["job-title-2"], None), (5, [], "job-title-3")],
)
def test_D13_AAuditoriaLevaOsCargosReligados(
    operation: str,
    action: AuditAction,
    number: int,
    relinked: list[str],
    inherited: str | None,
) -> None:
    ctx = build_job_title_context()
    _build_tree(ctx.repository)

    getattr(ctx.service, operation)(ADMIN, f"job-title-{number}")

    event = ctx.audit.list_events()[-1]
    assert event.action is action
    assert event.metadata["relinkedJobTitleIds"] == relinked
    assert event.metadata["inheritedParentJobTitleId"] == inherited
    # So a inativacao cancela convites.
    assert ("operationKey" in event.metadata) is (operation == "inactivate")
