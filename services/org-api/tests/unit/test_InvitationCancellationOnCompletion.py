"""Cancelamento dos convites ao concluir as cinco operacoes (SPEC-010, T037; D1, D3, D21 e D24).

Cenarios 2.1, 2.2 e 2.5: cada operacao cancela no alcance dela, por ultimo e so quando nada a
impede. Os testes do cliente conferem os blocos de ate 100 alvos.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, replace

import httpx
import pytest
from history_support import history_recorder
from invitation_cancellation_support import FakeInvitationCanceller, build_cancellations
from job_title_fixtures import ADMIN as JOB_TITLE_ADMIN
from job_title_fixtures import build_job_title_context, make_job_title
from property_fixtures import ADMIN as PROPERTY_ADMIN
from property_fixtures import build_context, property_data
from sector_fixtures import FIXED_NOW, SECTOR_ADMIN, build_sector_context

from org_api.application.errors import (
    DependencyUnavailableError,
    JobTitleHasLinkedUsersError,
    OperationBlockedError,
    PropertyHasLinkedUsersError,
    SectorHasLinkedUsersError,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.ports.invitation_canceller import (
    CancellationRequest,
    CancellationTarget,
    InvitationCancellationError,
)
from org_api.application.ports.job_title_usage_inspector import JobTitleUsage
from org_api.application.ports.property_type_sector_inspector import (
    BlockedSector,
    BlockingProperty,
    SectorRemovalLinks,
)
from org_api.application.ports.sector_catalog import SectorRef
from org_api.application.ports.sector_link_inspector import SectorBlockingLinks
from org_api.application.ports.structure_link_counter import StructureLinkCount
from org_api.application.property_type_sector_service import PropertyTypeSectorService
from org_api.application.sector_job_title_service import SectorJobTitleService
from org_api.domain.permissions import (
    PROPERTY_TYPES_SECTORS_UPDATE,
    SECTOR_JOB_TITLES_UPDATE,
    GrantedPermission,
    Principal,
)
from org_api.domain.property import PropertyType
from org_api.domain.sector import Sector, SectorType
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.clients import (
    CircuitBreaker,
    UsersApiInvitationCancellationClient,
)
from org_api.infrastructure.repositories import (
    InMemoryJobTitleRepository,
    InMemoryPropertyTypeSectorRepository,
    InMemorySectorCatalog,
    InMemorySectorJobTitleRepository,
    InMemorySectorRepository,
)

LISTS_ADMIN = Principal(
    user_id="user-1",
    permissions=(
        GrantedPermission(PROPERTY_TYPES_SECTORS_UPDATE),
        GrantedPermission(SECTOR_JOB_TITLES_UPDATE),
    ),
)


class _JobTitleUsage:
    def __init__(self) -> None:
        self.usage = JobTitleUsage()

    def inspect(self, job_title_id: str) -> JobTitleUsage:
        del job_title_id
        return self.usage


class _TypeLinks:
    def __init__(self) -> None:
        self.links = SectorRemovalLinks(property_ids=("p-1", "p-2"))
        self.calls = 0

    def inspect_removal(self, property_type, sector_ids) -> SectorRemovalLinks:
        del property_type, sector_ids
        self.calls += 1
        return self.links


class _JobTitleLinks:
    def __init__(self) -> None:
        self.linked = 0
        self.calls = 0

    def count_job_titles(self, job_title_ids, sector_id=None):
        del sector_id
        self.calls += 1
        return {item: StructureLinkCount(self.linked, 0) for item in job_title_ids}


@dataclass
class Case:
    """Uma operacao pronta para concluir, com como impedi-la e como ler o que ela muda."""

    run: Callable[[], object]
    canceller: FakeInvitationCanceller
    audit: InMemoryAuditTrail
    state: Callable[[], object]
    block: Callable[[], None]
    blocked_error: type[OperationBlockedError]
    operation: str
    resource: tuple[str, str]
    reason: str
    targets: tuple[CancellationTarget, ...]


def _property() -> Case:
    ctx = build_context()
    property_id = ctx.service.create(PROPERTY_ADMIN, property_data()).property.property_id

    return Case(
        run=lambda: ctx.service.inactivate(PROPERTY_ADMIN, property_id, expected_version=1),
        canceller=ctx.canceller,
        audit=ctx.audit,
        state=lambda: ctx.repository.get_by_id(property_id),
        block=lambda: ctx.counter.counts.update({property_id: 3}),
        blocked_error=PropertyHasLinkedUsersError,
        operation="inactivateProperty",
        resource=("property", property_id),
        reason="property_inactivated",
        targets=(CancellationTarget(property_ids=(property_id,)),),
    )


def _sector() -> Case:
    ctx = build_sector_context()
    ctx.repository.save(
        Sector.new("s-1", "Recepção", SectorType.OPERATIONAL, FIXED_NOW, code="SET-0001"),
        NO_HISTORY
    )

    def block() -> None:
        ctx.links.links["s-1"] = SectorBlockingLinks(property_types=("hotel",))

    return Case(
        run=lambda: ctx.service.inactivate(SECTOR_ADMIN, "s-1", expected_version=1),
        canceller=ctx.canceller,
        audit=ctx.audit,
        state=lambda: ctx.repository.get_by_id("s-1"),
        block=block,
        blocked_error=SectorHasLinkedUsersError,
        operation="inactivateSector",
        resource=("sector", "s-1"),
        reason="sector_inactivated",
        targets=(CancellationTarget(sector_id="s-1"),),
    )


def _job_title() -> Case:
    usage = _JobTitleUsage()
    ctx = build_job_title_context(usage_inspector=usage)
    ctx.repository.save(make_job_title(1), NO_HISTORY)

    def block() -> None:
        usage.usage = JobTitleUsage(linked_users_count=2)

    return Case(
        run=lambda: ctx.service.inactivate(JOB_TITLE_ADMIN, "job-title-1"),
        canceller=ctx.canceller,
        audit=ctx.audit,
        state=lambda: ctx.repository.get_by_id("job-title-1"),
        block=block,
        blocked_error=JobTitleHasLinkedUsersError,
        operation="inactivateJobTitle",
        resource=("job_title", "job-title-1"),
        reason="job_title_inactivated",
        targets=(CancellationTarget(job_title_id="job-title-1"),),
    )


@dataclass
class TypeContext:
    service: PropertyTypeSectorService
    repository: InMemoryPropertyTypeSectorRepository
    inspector: _TypeLinks
    canceller: FakeInvitationCanceller
    audit: InMemoryAuditTrail


def _type_context() -> TypeContext:
    repository = InMemoryPropertyTypeSectorRepository()
    repository.replace(PropertyType.HOTEL, ("s-1", "s-2", "s-3"), expected_version=1, history=NO_HISTORY)
    inspector = _TypeLinks()
    canceller = FakeInvitationCanceller()
    audit = InMemoryAuditTrail()
    service = PropertyTypeSectorService(
        repository=repository,
        sector_catalog=InMemorySectorCatalog(
            [SectorRef(f"s-{number}", f"Setor {number}", True) for number in range(1, 5)]
        ),
        audit_trail=audit,
        cancellations=build_cancellations(audit, canceller),
        history_recorder=history_recorder(),
        inspector=inspector,
    )

    return TypeContext(service, repository, inspector, canceller, audit)


def _type_sectors() -> Case:
    ctx = _type_context()

    def block() -> None:
        ctx.inspector.links = replace(
            ctx.inspector.links,
            blocked=(BlockedSector("s-1", "Setor 1", (BlockingProperty("p-1", "Hotel", 2, 0),)),),
        )

    return Case(
        run=lambda: ctx.service.replace(LISTS_ADMIN, PropertyType.HOTEL, ["s-3"], 2),
        canceller=ctx.canceller,
        audit=ctx.audit,
        state=lambda: ctx.repository.get(PropertyType.HOTEL),
        block=block,
        blocked_error=OperationBlockedError,
        operation="replacePropertyTypeSectors",
        resource=("property_type", "hotel"),
        reason="sector_removed_from_property_type",
        targets=(
            CancellationTarget(property_ids=("p-1", "p-2"), sector_id="s-1"),
            CancellationTarget(property_ids=("p-1", "p-2"), sector_id="s-2"),
        ),
    )


@dataclass
class ListContext:
    service: SectorJobTitleService
    repository: InMemorySectorJobTitleRepository
    counter: _JobTitleLinks
    canceller: FakeInvitationCanceller
    audit: InMemoryAuditTrail


def _list_context() -> ListContext:
    sectors = InMemorySectorRepository(
        [Sector.new("s-1", "Recepção", SectorType.OPERATIONAL, FIXED_NOW, code="SET-0001")]
    )
    job_titles = InMemoryJobTitleRepository([make_job_title(number) for number in range(1, 5)])
    repository = InMemorySectorJobTitleRepository(sectors, job_titles)
    repository.replace("s-1", ("job-title-1", "job-title-2", "job-title-3"), expected_version=1, history=NO_HISTORY)
    counter = _JobTitleLinks()
    canceller = FakeInvitationCanceller()
    audit = InMemoryAuditTrail()
    service = SectorJobTitleService(
        repository=repository,
        sectors=sectors,
        job_titles=job_titles,
        audit_trail=audit,
        link_counter=counter,  # type: ignore[arg-type]
        cancellations=build_cancellations(audit, canceller),
        history_recorder=history_recorder(),
    )

    return ListContext(service, repository, counter, canceller, audit)


def _sector_job_titles() -> Case:
    ctx = _list_context()

    def block() -> None:
        ctx.counter.linked = 1

    return Case(
        run=lambda: ctx.service.replace(LISTS_ADMIN, "s-1", ["job-title-3"], 2),
        canceller=ctx.canceller,
        audit=ctx.audit,
        state=lambda: ctx.repository.get("s-1"),
        block=block,
        blocked_error=OperationBlockedError,
        operation="replaceSectorJobTitles",
        resource=("sector", "s-1"),
        reason="job_title_removed_from_sector",
        targets=(
            CancellationTarget(sector_id="s-1", job_title_id="job-title-1"),
            CancellationTarget(sector_id="s-1", job_title_id="job-title-2"),
        ),
    )


CASES = {
    "inactivateProperty": _property,
    "inactivateSector": _sector,
    "inactivateJobTitle": _job_title,
    "replacePropertyTypeSectors": _type_sectors,
    "replaceSectorJobTitles": _sector_job_titles,
}


@pytest.fixture(params=CASES, ids=str)
def case(request: pytest.FixtureRequest) -> Case:
    return CASES[request.param]()


def test_Cenarios21E22_CadaOperacaoCancelaComOsAlvosEOMotivoDeD3(case: Case) -> None:
    """D21: a chamada acontece mesmo com a contagem de convites em zero."""

    case.run()

    assert case.canceller.requests == [
        CancellationRequest(
            operation_key="operation-1",
            reason=case.reason,
            operation=case.operation,
            resource_type=case.resource[0],
            resource_id=case.resource[1],
            targets=case.targets,
        )
    ]


def test_Cenario21_OCancelamentoAconteceAntesDeAMudancaAparecer(case: Case) -> None:
    before = case.state()
    seen: list[object] = []
    original = case.canceller.cancel

    def cancel(request: CancellationRequest) -> int:
        seen.append(case.state())
        return original(request)

    case.canceller.cancel = cancel  # type: ignore[method-assign]
    case.run()

    assert seen == [before]
    assert case.state() != before


def test_Cenario21_AAuditoriaLevaAChaveEAQuantidade(case: Case) -> None:
    case.canceller.cancelled_count = 4

    result = case.run()

    event = case.audit.list_events()[-1]
    assert event.success is True
    assert event.metadata["operationKey"] == "operation-1"
    assert event.metadata["cancelledInvitationsCount"] == 4
    assert result.cancelled_invitations_count == 4  # type: ignore[attr-defined]


def test_Cenario25_NaRecusaNadaECanceladoNemGravado(case: Case) -> None:
    case.block()
    before = case.state()
    events = len(case.audit.list_events())

    with pytest.raises(case.blocked_error):
        case.run()

    assert case.canceller.requests == []
    assert case.state() == before
    assert len(case.audit.list_events()) == events


def test_Cenario25_SemAConfirmacaoDoCancelamentoNadaEGravado(case: Case) -> None:
    case.canceller.error = InvitationCancellationError(status_code=503)
    before = case.state()
    events = len(case.audit.list_events())

    with pytest.raises(DependencyUnavailableError):
        case.run()

    assert case.state() == before
    assert len(case.audit.list_events()) == events


def test_D21_SubstituirSetoresSoAcrescentandoNaoChamaOServicoDeUsuarios() -> None:
    ctx = _type_context()

    view = ctx.service.replace(LISTS_ADMIN, PropertyType.HOTEL, ["s-1", "s-2", "s-3", "s-4"], 2)

    assert (ctx.inspector.calls, ctx.canceller.requests) == (0, [])
    assert view.cancelled_invitations_count == 0
    assert ctx.audit.list_events()[-1].metadata == {"cancelledInvitationsCount": 0}


def test_D21_SubstituirCargosSoAcrescentandoNaoChamaOServicoDeUsuarios() -> None:
    ctx = _list_context()
    wanted = ["job-title-1", "job-title-2", "job-title-3", "job-title-4"]

    view = ctx.service.replace(LISTS_ADMIN, "s-1", wanted, 2)

    assert (ctx.counter.calls, ctx.canceller.requests) == (0, [])
    assert view.cancelled_invitations_count == 0


def test_D21_TipoSemPropriedadeRetiraOSetorSemCancelar() -> None:
    """Um alvo so com `sectorId` cancelaria os convites do setor em toda a rede."""

    ctx = _type_context()
    ctx.inspector.links = SectorRemovalLinks()

    view = ctx.service.replace(LISTS_ADMIN, PropertyType.HOTEL, [], 2)

    assert view.sectors == ()
    assert ctx.canceller.requests == []


class _UsersApi:
    """Responde ao cancelamento com um convite por alvo."""

    def __init__(self) -> None:
        self.bodies: list[dict[str, object]] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        self.bodies.append(body)

        return httpx.Response(
            200,
            json={
                "success": True,
                "data": {
                    "operationKey": body["operationKey"],
                    "cancelledCount": len(body["targets"]),
                },
            },
        )


def _send(users: _UsersApi, *targets: CancellationTarget) -> int:
    client = UsersApiInvitationCancellationClient(
        client=httpx.Client(
            base_url="http://users-api/api/v1", transport=httpx.MockTransport(users)
        ),
        circuit_breaker=CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
    )

    return client.for_request("token", "corr-1").cancel(
        CancellationRequest(
            operation_key="chave",
            reason="job_title_removed_from_sector",
            operation="replaceSectorJobTitles",
            resource_type="sector",
            resource_id="s-1",
            targets=targets,
        )
    )


def test_D24_MaisDeCemAlvosVaoEmBlocosComAChaveNumeradaEASoma() -> None:
    users = _UsersApi()

    total = _send(
        users, *(CancellationTarget(sector_id="s-1", job_title_id=f"c-{n}") for n in range(201))
    )

    assert total == 201
    assert [(body["operationKey"], len(body["targets"])) for body in users.bodies] == [
        ("chave", 100),
        ("chave:2", 100),
        ("chave:3", 1),
    ]


def test_AlvoComMaisDeMilPropriedadesEDivididoSemPerderOSetor() -> None:
    """O contrato aceita ate 1000 `propertyIds` por alvo; a divisao mantem o alcance."""

    users = _UsersApi()

    _send(
        users,
        CancellationTarget(property_ids=tuple(f"p-{n}" for n in range(1001)), sector_id="s-1"),
    )

    [body] = users.bodies
    assert [(target["sectorId"], len(target["propertyIds"])) for target in body["targets"]] == [
        ("s-1", 1000),
        ("s-1", 1),
    ]
