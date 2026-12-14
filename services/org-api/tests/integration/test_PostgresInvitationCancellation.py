"""Cancelamento dos convites dentro da transacao, num PostgreSQL de verdade (SPEC-010, T046).

Cenarios 2.1 e 2.5 nas cinco operacoes: a trava, o cancelamento antes da confirmacao, as escritas
simultaneas e a confirmacao que falha depois do cancelamento (D1, D13 e D18). Rodam so quando
ORG_TEST_POSTGRES_URL aponta para um banco vazio e descartavel.
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable, Iterator
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from invitation_cancellation_support import (
    FakeInvitationCanceller,
    RecordingCancellationFailureLog,
    build_cancellations,
)
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError

from org_api.application.errors import (
    DependencyUnavailableError,
    PreconditionFailedError,
    SectorAlreadyExistsError,
    StructureConfirmationError,
    UnknownJobTitlesError,
)
from org_api.application.job_title_service import JobTitleService
from org_api.application.ports.collaborator_counter import PropertyLinkCount
from org_api.application.ports.invitation_canceller import (
    CancellationRequest,
    InvitationCancellationError,
)
from org_api.application.ports.property_type_sector_inspector import SectorRemovalLinks
from org_api.application.ports.structure_link_counter import StructureLinkCount
from org_api.application.property_service import PropertyService
from org_api.application.property_type_sector_service import PropertyTypeSectorService
from org_api.application.sector_job_title_service import SectorJobTitleService
from org_api.application.sector_service import SectorService
from org_api.domain.audit import AuditAction
from org_api.domain.job_title import (
    JobTitle,
    JobTitleAlreadyInactiveError,
    JobTitleData,
)
from org_api.domain.permissions import (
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
    create_database_engine,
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

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
# Uma espera em ciclo aparece como DeadlockDetected em 1 s; o limite so evita travar a suite.
WAIT_SECONDS = 20

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina ORG_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)

ADMIN = Principal(
    user_id="admin",
    permissions=tuple(
        GrantedPermission(code)
        for code in (
            PROPERTIES_UPDATE,
            SECTORS_UPDATE,
            JOB_TITLES_UPDATE,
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


def _alembic() -> Config:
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
        )
        self.job_title_service = JobTitleService(
            repository=self.job_titles,
            code_sequence=codes,
            audit_trail=self.audit,
            cancellations=cancellations,
        )
        self.type_service = PropertyTypeSectorService(
            repository=self.type_sectors,
            sector_catalog=RepositorySectorCatalog(self.sectors),
            audit_trail=self.audit,
            cancellations=cancellations,
            inspector=links,
        )
        self.list_service = SectorJobTitleService(
            repository=self.sector_job_titles,
            sectors=self.sectors,
            job_titles=self.job_titles,
            audit_trail=self.audit,
            link_counter=links,
            cancellations=cancellations,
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
            )
        )
        for number in (1, 2):
            self.sectors.save(
                Sector.new(
                    f"s-{number}",
                    f"Setor {number}",
                    SectorType.OPERATIONAL,
                    NOW,
                    code=f"SET-000{number}",
                )
            )
        for number in (1, 2, 3):
            self.job_titles.save(
                JobTitle.new(
                    f"c-{number}", f"CAR-000{number}", JobTitleData(f"Cargo {number}"), NOW
                )
            )
        # `s-2` fica vinculado ao tipo e com a lista de cargos; `s-1` e o que pode ser inativado.
        self.type_sectors.replace(PropertyType.HOTEL, ("s-2",), expected_version=1)
        self.sector_job_titles.replace("s-2", ("c-1", "c-2"), expected_version=1)


@pytest.fixture
def structure(monkeypatch: pytest.MonkeyPatch) -> Iterator[Structure]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    try:
        built = Structure(engine)
        built.seed()
        yield built
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


@dataclass(frozen=True)
class Operation:
    """Operacao, leitura do que ela muda, linha travada e recusa da segunda simultanea."""

    run: Callable[[Structure], object]
    state: Callable[[Structure], object]
    locked_row: str
    late_error: type[Exception]


OPERATIONS = {
    "inactivateProperty": Operation(
        run=lambda s: s.property_service.inactivate(ADMIN, "p-1", expected_version=1),
        state=lambda s: s.properties.get_by_id("p-1"),
        locked_row="select 1 from properties where id = 'p-1'",
        late_error=PreconditionFailedError,
    ),
    "inactivateSector": Operation(
        run=lambda s: s.sector_service.inactivate(ADMIN, "s-1", expected_version=1),
        state=lambda s: s.sectors.get_by_id("s-1"),
        locked_row="select 1 from sectors where id = 's-1'",
        late_error=PreconditionFailedError,
    ),
    "inactivateJobTitle": Operation(
        run=lambda s: s.job_title_service.inactivate(ADMIN, "c-3"),
        state=lambda s: s.job_titles.get_by_id("c-3"),
        locked_row="select 1 from job_titles where id = 'c-3'",
        late_error=JobTitleAlreadyInactiveError,
    ),
    "replacePropertyTypeSectors": Operation(
        run=lambda s: s.type_service.replace(ADMIN, PropertyType.HOTEL, [], 2),
        state=lambda s: s.type_sectors.get(PropertyType.HOTEL),
        locked_row="select 1 from property_type_sector_versions where property_type = 'hotel'",
        late_error=PreconditionFailedError,
    ),
    "replaceSectorJobTitles": Operation(
        run=lambda s: s.list_service.replace(ADMIN, "s-2", ["c-2"], 2),
        state=lambda s: s.sector_job_titles.get("s-2"),
        locked_row="select 1 from sector_job_title_versions where sector_id = 's-2'",
        late_error=PreconditionFailedError,
    ),
}


@pytest.fixture(params=OPERATIONS, ids=str)
def operation(request: pytest.FixtureRequest) -> Operation:
    return OPERATIONS[request.param]


def _wait_for_blocked(engine: Engine, future: Future[Any]) -> None:
    """Espera ate outra transacao parar numa trava; falha se ela terminar sem esperar."""

    deadline = time.monotonic() + WAIT_SECONDS
    while time.monotonic() < deadline:
        with engine.connect() as connection:
            waiting = connection.scalar(
                text(
                    "select count(*) from pg_stat_activity"
                    " where datname = current_database() and wait_event_type = 'Lock'"
                )
            )
            if waiting:
                return
        assert not future.done(), "a escrita simultanea terminou sem esperar a trava"
        time.sleep(0.02)

    raise AssertionError("nenhuma transacao ficou a espera da trava")


def _run_during(
    structure: Structure, first: Callable[[], object], second: Callable[[], object]
) -> Future[Any]:
    """Roda `second` em outra thread enquanto `first` esta no cancelamento dos convites."""

    started: list[Future[Any]] = []
    with ThreadPoolExecutor(max_workers=1) as pool:

        def during() -> None:
            structure.canceller.during = None
            started.append(pool.submit(second))
            _wait_for_blocked(structure.engine, started[0])

        structure.canceller.during = during
        first()
        started[0].exception(timeout=WAIT_SECONDS)

    return started[0]


def test_Cenario21_OCancelamentoRodaComOTravadoEAMudancaAindaForaDoBanco(
    structure: Structure, operation: Operation
) -> None:
    before = operation.state(structure)
    seen: list[object] = []

    def during() -> None:
        with pytest.raises(OperationalError), structure.engine.begin() as connection:
            connection.execute(text(f"{operation.locked_row} for update nowait"))
        seen.append(operation.state(structure))

    structure.canceller.during = during
    operation.run(structure)

    assert seen == [before]
    assert operation.state(structure) != before


def test_Cenario25_SemOCancelamentoATransacaoEDesfeita(
    structure: Structure, operation: Operation
) -> None:
    before = operation.state(structure)
    structure.canceller.error = InvitationCancellationError(status_code=503)

    with pytest.raises(DependencyUnavailableError):
        operation.run(structure)

    assert operation.state(structure) == before
    assert structure.audit.list_events() == []


def test_DuasOperacoesSimultaneasCancelamUmaVezSo(
    structure: Structure, operation: Operation
) -> None:
    second = _run_during(
        structure,
        lambda: operation.run(structure),
        lambda: operation.run(structure),
    )

    assert isinstance(second.exception(), operation.late_error)
    assert len(structure.canceller.requests) == 1


def test_D13_AConexaoQueCaiDepoisDoCancelamentoDesfazERegistraAExcecao(
    structure: Structure, operation: Operation
) -> None:
    """A conexao da transacao e encerrada no servidor antes do commit."""

    before = operation.state(structure)

    def during() -> None:
        with structure.engine.begin() as connection:
            ended = connection.scalar(
                text(
                    "select count(pg_terminate_backend(pid)) from pg_stat_activity"
                    " where datname = current_database() and state = 'idle in transaction'"
                )
            )
        assert ended == 1

    structure.canceller.during = during

    with pytest.raises(StructureConfirmationError):
        operation.run(structure)

    assert operation.state(structure) == before
    [event] = structure.audit.list_events()
    assert event.action is AuditAction.INVITATION_CANCELLATION_WITHOUT_STRUCTURE_CHANGE
    assert event.metadata["cancellationOutcome"] == "confirmed"
    assert event.metadata["cancelledInvitationsCount"] == 2
    assert len(structure.failures.failures) == 1


def test_AInativacaoDaPropriedadeEncerraOsResponsaveisNaMesmaTransacao(
    structure: Structure,
) -> None:
    """SPEC-013: `property_managers` so fica vazia com a confirmacao."""

    def count() -> int:
        with structure.engine.connect() as connection:
            return connection.scalar(text("select count(*) from property_managers")) or 0

    seen: list[int] = []
    structure.canceller.during = lambda: seen.append(count())

    OPERATIONS["inactivateProperty"].run(structure)

    assert (seen, count()) == ([1], 0)
    metadata = structure.audit.list_events()[-1].metadata
    assert [item["userId"] for item in metadata["endedResponsibilities"]] == ["user-10"]
    assert metadata["cancelledInvitationsCount"] == 2


def test_ARestricaoDoBancoApareceAntesDoCancelamento(structure: Structure) -> None:
    """O cancelamento nao se desfaz: a violacao precisa aparecer antes dele."""

    current = structure.sectors.get_by_id("s-1")
    assert current is not None
    calls: list[int] = []

    with pytest.raises(SectorAlreadyExistsError):
        structure.sectors.save(
            current.edited("Setor 2", SectorType.OPERATIONAL, NOW),
            before_commit=lambda: calls.append(1),
        )

    assert calls == []


@pytest.mark.parametrize("write", ["update", "update_parent"])
def test_D18_AEscritaDeOutroCargoEsperaAInativacao(structure: Structure, write: str) -> None:
    """O `save` e a mudanca de superior tomam a mesma trava da arvore."""

    service = structure.job_title_service
    writes: dict[str, Callable[[], object]] = {
        "update": lambda: service.update(ADMIN, "c-1", JobTitleData("Cargo novo")),
        "update_parent": lambda: service.update_parent(ADMIN, "c-1", "c-2"),
    }

    second = _run_during(
        structure, lambda: service.inactivate(ADMIN, "c-3"), writes[write]
    )

    assert second.exception() is None
    assert not structure.job_titles.get_by_id("c-3").is_active  # type: ignore[union-attr]


def test_AEdicaoQueEsperouAInativacaoNaoReativaOCargo(structure: Structure) -> None:
    """Os convites do cargo ja foram cancelados: a edicao troca so o nome e a descricao."""

    service = structure.job_title_service

    second = _run_during(
        structure,
        lambda: service.inactivate(ADMIN, "c-3"),
        lambda: service.update(ADMIN, "c-3", JobTitleData("Cargo novo")),
    )

    assert second.exception() is None
    stored = structure.job_titles.get_by_id("c-3")
    assert stored is not None
    assert (stored.name, stored.is_active) == ("Cargo novo", False)


def test_OCargoInativadoNaoEntraNaListaQueEsperavaPorEle(structure: Structure) -> None:
    second = _run_during(
        structure,
        lambda: structure.job_title_service.inactivate(ADMIN, "c-3"),
        lambda: structure.list_service.replace(ADMIN, "s-2", ["c-1", "c-2", "c-3"], 2),
    )

    assert isinstance(second.exception(), UnknownJobTitlesError)
    assert structure.sector_job_titles.get("s-2").job_title_ids == ("c-1", "c-2")


def test_AInativacaoDoCargoEsperaASubstituicaoDaListaSemDeadlock(structure: Structure) -> None:
    """A substituicao bloqueia os cargos que ficam; a inativacao ja tem a trava da arvore."""

    second = _run_during(
        structure,
        lambda: structure.list_service.replace(ADMIN, "s-2", ["c-2"], 2),
        lambda: structure.job_title_service.inactivate(ADMIN, "c-2"),
    )

    assert second.exception() is None
    assert structure.sector_job_titles.get("s-2").job_title_ids == ("c-2",)
    assert not structure.job_titles.get_by_id("c-2").is_active  # type: ignore[union-attr]
    assert len(structure.canceller.requests) == 2


def test_OSetorInativadoNaoEVinculadoAoTipoQueEsperavaPorEle(structure: Structure) -> None:
    second = _run_during(
        structure,
        lambda: structure.sector_service.inactivate(ADMIN, "s-1", expected_version=1),
        lambda: structure.type_service.replace(ADMIN, PropertyType.HOTEL, ["s-2", "s-1"], 2),
    )

    assert second.exception() is not None
    assert structure.type_sectors.get(PropertyType.HOTEL).sector_ids == ("s-2",)
