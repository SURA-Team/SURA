"""Estrutura sobre o PostgreSQL e escritas simultaneas, para os testes de integracao (SPEC-010)."""

from __future__ import annotations

import time
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from alembic.config import Config
from history_support import history_recorder
from invitation_cancellation_support import (
    FakeInvitationCanceller,
    RecordingCancellationFailureLog,
    build_cancellations,
)
from sqlalchemy import text
from sqlalchemy.engine import Engine

from org_api.application.history_recorder import NO_HISTORY
from org_api.application.job_title_service import JobTitleService
from org_api.application.ports.collaborator_counter import PropertyLinkCount
from org_api.application.ports.invitation_canceller import (
    CancellationRequest,
)
from org_api.application.ports.property_type_sector_inspector import SectorRemovalLinks
from org_api.application.ports.structure_link_counter import StructureLinkCount
from org_api.application.property_service import PropertyService
from org_api.application.property_type_sector_service import PropertyTypeSectorService
from org_api.application.sector_job_title_service import SectorJobTitleService
from org_api.application.sector_service import SectorService
from org_api.domain.job_title import (
    JobTitle,
    JobTitleData,
)
from org_api.domain.permissions import (
    JOB_TITLES_DELETE,
    JOB_TITLES_UPDATE,
    PROPERTIES_UPDATE,
    PROPERTY_TYPES_SECTORS_UPDATE,
    SECTOR_JOB_TITLES_UPDATE,
    SECTORS_UPDATE,
    GrantedPermission,
    Principal,
)
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.domain.sector import Sector, SectorType
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.database import (
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    InMemoryCodeSequence,
    PostgresJobTitleRepository,
    PostgresPropertyRepository,
    PostgresPropertyTypeSectorRepository,
    PostgresSectorJobTitleRepository,
    PostgresSectorRepository,
    PropertyTypeSectorLinkInspector,
    RepositorySectorCatalog,
)

SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
# Uma espera em ciclo aparece como DeadlockDetected em 1 s; o limite so evita travar a suite.
WAIT_SECONDS = 20

ADMIN = Principal(
    user_id="admin",
    permissions=tuple(
        GrantedPermission(code)
        for code in (
            PROPERTIES_UPDATE,
            SECTORS_UPDATE,
            JOB_TITLES_UPDATE,
            JOB_TITLES_DELETE,
            PROPERTY_TYPES_SECTORS_UPDATE,
            SECTOR_JOB_TITLES_UPDATE,
        )
    ),
)


class _NoLinks:
    """Contagens do Servico de Usuarios e fotos, sempre vazias."""

    def count_property_links(self, property_ids):  # type: ignore[no-untyped-def]
        return {property_id: PropertyLinkCount(0, 0) for property_id in property_ids}

    def count_sector(self, sector_id):  # type: ignore[no-untyped-def]
        del sector_id
        return StructureLinkCount(0, 0)

    def count_job_titles(self, job_title_ids, sector_id=None):  # type: ignore[no-untyped-def]
        del sector_id
        return {job_title_id: StructureLinkCount(0, 0) for job_title_id in job_title_ids}

    def count_by_sector(self, sector_ids):  # type: ignore[no-untyped-def]
        return dict.fromkeys(sector_ids, 0)

    def inspect_removal(self, property_type, sector_ids):  # type: ignore[no-untyped-def]
        del property_type, sector_ids
        return SectorRemovalLinks(property_ids=("p-1",))


class _Canceller(FakeInvitationCanceller):
    """Roda `during` no lugar da chamada HTTP, com a transacao do org-api aberta."""

    during: Callable[[], None] | None = None

    def cancel(self, request: CancellationRequest) -> int:
        count = super().cancel(request)
        if self.during is not None:
            self.during()

        return count


def alembic_config() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


class Structure:
    """Uma propriedade, dois setores e tres cargos, com os servicos sobre o PostgreSQL."""

    def __init__(self, engine: Engine) -> None:
        factory = create_session_factory(engine)
        self.engine = engine
        self.properties = PostgresPropertyRepository(factory)
        self.sectors = PostgresSectorRepository(factory)
        self.job_titles = PostgresJobTitleRepository(factory)
        self.type_sectors = PostgresPropertyTypeSectorRepository(factory)
        self.sector_job_titles = PostgresSectorJobTitleRepository(factory)
        self.canceller = _Canceller(cancelled_count=2)
        self.audit = InMemoryAuditTrail()
        self.failures = RecordingCancellationFailureLog()
        recorder = history_recorder()
        cancellations = build_cancellations(self.audit, self.canceller, self.failures)
        links: Any = _NoLinks()
        codes = InMemoryCodeSequence()
        self.property_service = PropertyService(
            repository=self.properties,
            code_sequence=codes,
            collaborator_counter=links,
            audit_trail=self.audit,
            photo_url_resolver=links,
            photo_file_links=links,
            cancellations=cancellations,
            history_recorder=recorder,
        )
        self.sector_service = SectorService(
            repository=self.sectors,
            audit_trail=self.audit,
            link_inspector=PropertyTypeSectorLinkInspector(
                self.type_sectors, links, self.sector_job_titles
            ),
            property_type_sectors=self.type_sectors,
            property_counter=self.properties,
            code_sequence=codes,
            collaborator_counter=links,
            cancellations=cancellations,
            history_recorder=recorder,
        )
        self.job_title_service = JobTitleService(
            repository=self.job_titles,
            code_sequence=codes,
            audit_trail=self.audit,
            cancellations=cancellations,
            history_recorder=recorder,
        )
        self.type_service = PropertyTypeSectorService(
            repository=self.type_sectors,
            sector_catalog=RepositorySectorCatalog(self.sectors),
            audit_trail=self.audit,
            cancellations=cancellations,
            history_recorder=recorder,
            inspector=links,
        )
        self.list_service = SectorJobTitleService(
            repository=self.sector_job_titles,
            sectors=self.sectors,
            job_titles=self.job_titles,
            audit_trail=self.audit,
            link_counter=links,
            cancellations=cancellations,
            history_recorder=recorder,
        )

    def seed(self) -> None:
        self.properties.save(
            Property(
                property_id="p-1",
                code="PRO-0001",
                data=PropertyData(
                    name="Hotel Centro",
                    document="11111111000111",
                    type=PropertyType.HOTEL,
                    status=PropertyStatus.ACTIVE,
                    state_code="PR",
                    city="Curitiba",
                    zip_code="80000100",
                    address_line="Rua A, 1",
                    managers=(PropertyManagerAssignment("user-10", True, NOW),),
                ),
                created_at=NOW,
                updated_at=NOW,
            ),
            NO_HISTORY,
        )
        for number in (1, 2):
            self.sectors.save(
                Sector.new(
                    f"s-{number}",
                    f"Setor {number}",
                    SectorType.OPERATIONAL,
                    NOW,
                    code=f"SET-000{number}",
                ),
                NO_HISTORY,
            )
        for number in (1, 2, 3):
            self.job_titles.save(
                JobTitle.new(
                    f"c-{number}", f"CAR-000{number}", JobTitleData(f"Cargo {number}"), NOW
                ),
                NO_HISTORY,
            )
        # `s-2` fica vinculado ao tipo e com a lista de cargos; `s-1` e o que pode ser inativado.
        self.type_sectors.replace(PropertyType.HOTEL, ("s-2",), expected_version=1, history=NO_HISTORY)
        self.sector_job_titles.replace("s-2", ("c-1", "c-2"), expected_version=1, history=NO_HISTORY)


def wait_for_blocked(engine: Engine, future: Future[Any], count: int = 1) -> None:
    """Espera ate `count` transacoes pararem numa trava; falha se `future` nao esperar."""

    deadline = time.monotonic() + WAIT_SECONDS
    while time.monotonic() < deadline:
        with engine.connect() as connection:
            waiting = connection.scalar(
                text(
                    "select count(*) from pg_stat_activity"
                    " where datname = current_database() and wait_event_type = 'Lock'"
                )
            )
            if (waiting or 0) >= count:
                return
        assert not future.done(), "a escrita simultanea terminou sem esperar a trava"
        time.sleep(0.02)

    raise AssertionError("nenhuma transacao ficou a espera da trava")


def run_during(
    structure: Structure, first: Callable[[], object], second: Callable[[], object]
) -> Future[Any]:
    """Roda `second` em outra thread enquanto `first` esta no cancelamento dos convites."""

    started: list[Future[Any]] = []
    with ThreadPoolExecutor(max_workers=1) as pool:

        def during() -> None:
            structure.canceller.during = None
            started.append(pool.submit(second))
            wait_for_blocked(structure.engine, started[0])

        structure.canceller.during = during
        first()
        started[0].exception(timeout=WAIT_SECONDS)

    return started[0]
