"""Retirada dos cargos da lista do setor inativado (SPEC-010, cenario 3.1; FR-008 e D8).

Os repositorios em memoria e SQL (em SQLite) seguem o mesmo comportamento.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest
from job_title_fixtures import make_job_title
from sector_fixtures import FIXED_NOW, SECTOR_ADMIN, build_sector_context
from sqlalchemy.pool import StaticPool

from org_api.application.errors import PreconditionFailedError
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.audit import AuditAction
from org_api.domain.sector import Sector, SectorType
from org_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    InMemoryJobTitleRepository,
    InMemorySectorJobTitleRepository,
    InMemorySectorRepository,
    PostgresJobTitleRepository,
    PostgresSectorJobTitleRepository,
    PostgresSectorRepository,
)


@dataclass
class Repositories:
    sectors: Any
    job_titles: Any
    lists: Any

    def inactivate(self, sector_id: str, before_commit: Callable[[], None]) -> int:
        current = self.sectors.get_by_id(sector_id)

        return self.sectors.inactivate(current.inactivated(FIXED_NOW), NO_HISTORY, before_commit)


def _in_memory() -> Repositories:
    sectors = InMemorySectorRepository()
    job_titles = InMemoryJobTitleRepository()

    return Repositories(sectors, job_titles, InMemorySectorJobTitleRepository(sectors, job_titles))


def _sql() -> Repositories:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)

    return Repositories(
        PostgresSectorRepository(factory),
        PostgresJobTitleRepository(factory),
        PostgresSectorJobTitleRepository(factory),
    )


@pytest.fixture(params=[_in_memory, _sql], ids=["memoria", "sql"])
def repositories(request: pytest.FixtureRequest) -> Repositories:
    """`s-1` e `s-2` listam os cargos 1 e 2; `s-3` nunca teve cargos."""

    built: Repositories = request.param()
    for number in (1, 2, 3):
        built.sectors.save(
            Sector.new(
                f"s-{number}",
                f"Setor {number}",
                SectorType.OPERATIONAL,
                FIXED_NOW,
                code=f"SET-000{number}",
            ),
            NO_HISTORY
        )
    for number in (1, 2):
        built.job_titles.save(make_job_title(number), NO_HISTORY)
    for sector_id in ("s-1", "s-2"):
        built.lists.replace(sector_id, ("job-title-1", "job-title-2"), expected_version=1, history=NO_HISTORY)

    return built


def test_Cenario31_AListaFicaVaziaEOsCargosSeguemAtivosENosOutrosSetores(
    repositories: Repositories,
) -> None:
    removed = repositories.inactivate("s-1", lambda: None)

    assert removed == 2
    assert not repositories.sectors.get_by_id("s-1").is_active
    emptied = repositories.lists.get("s-1")
    assert (emptied.job_title_ids, emptied.version) == ((), 3)
    other = repositories.lists.get("s-2")
    assert (other.job_title_ids, other.version) == (("job-title-1", "job-title-2"), 2)
    assert all(
        repositories.job_titles.get_by_id(f"job-title-{number}").is_active for number in (1, 2)
    )


def test_ListaQueNuncaTeveCargosTambemSobeAVersao(repositories: Repositories) -> None:
    assert repositories.inactivate("s-3", lambda: None) == 0

    current = repositories.lists.get("s-3")
    assert (current.job_title_ids, current.version) == ((), 2)


def test_ARecusaAntesDaConfirmacaoMantemOSetorEALista(repositories: Repositories) -> None:
    before = (repositories.sectors.get_by_id("s-1"), repositories.lists.get("s-1"))

    def refuse() -> None:
        raise RuntimeError("recusado")

    with pytest.raises(RuntimeError):
        repositories.inactivate("s-1", refuse)

    assert (repositories.sectors.get_by_id("s-1"), repositories.lists.get("s-1")) == before


def test_AVersaoDesatualizadaNaoEsvaziaALista(repositories: Repositories) -> None:
    stale = repositories.sectors.get_by_id("s-1").inactivated(FIXED_NOW)
    repositories.sectors.save(
        repositories.sectors.get_by_id("s-1").edited("Novo", SectorType.SUPPORT, FIXED_NOW),
        NO_HISTORY
    )

    with pytest.raises(PreconditionFailedError):
        repositories.sectors.inactivate(stale, NO_HISTORY, lambda: None)

    assert repositories.lists.get("s-1").version == 2


def test_D13_AAuditoriaLevaAQuantidadeDeCargosRetirados() -> None:
    ctx = build_sector_context()
    job_titles = InMemoryJobTitleRepository([make_job_title(1), make_job_title(2)])
    lists = InMemorySectorJobTitleRepository(ctx.repository, job_titles)
    ctx.repository.save(
        Sector.new("s-1", "Recepção", SectorType.OPERATIONAL, FIXED_NOW, code="SET-0001"),
        NO_HISTORY
    )
    lists.replace("s-1", ("job-title-1", "job-title-2"), expected_version=1, history=NO_HISTORY)

    ctx.service.inactivate(SECTOR_ADMIN, "s-1", expected_version=1)

    event = ctx.audit.list_events()[-1]
    assert event.action is AuditAction.SECTOR_INACTIVATED
    assert event.metadata == {
        "removedJobTitlesCount": 2,
        "cancelledInvitationsCount": 0,
        "operationKey": "operation-1",
    }
