"""Consultas previas `preview_*` das cinco operacoes (SPEC-010, T056; FR-017 e D6).

As contagens estao em `test_OperationAssessments.py`. Aqui se confere que a consulta previa
devolve essa mesma avaliacao, com a permissao e as recusas da acao, e nao grava nada.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import pytest
from history_support import history_recorder
from invitation_cancellation_support import FakeInvitationCanceller, build_cancellations
from job_title_fixtures import BASE_TIME, build_job_title_context, make_job_title
from property_fixtures import FIXED_NOW, build_context, property_data
from sector_fixtures import build_sector_context

from org_api.application.errors import (
    JobTitleNotFoundError,
    JobTitlesNotListedError,
    PermissionDeniedError,
    PropertyNotFoundError,
    SectorNotFoundError,
    SectorsNotListedError,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.property_type_sector_service import PropertyTypeSectorService
from org_api.application.sector_job_title_service import SectorJobTitleService
from org_api.domain.job_title import JobTitleAlreadyInactiveError
from org_api.domain.operation_impact import OperationImpact
from org_api.domain.permissions import (
    JOB_TITLES_UPDATE,
    PROPERTIES_UPDATE,
    PROPERTY_TYPES_SECTORS_UPDATE,
    SECTOR_JOB_TITLES_UPDATE,
    SECTORS_UPDATE,
    GrantedPermission,
    Principal,
)
from org_api.domain.property import Property, PropertyAlreadyInactiveError, PropertyType
from org_api.domain.sector import Sector, SectorAlreadyInactiveError, SectorType
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.repositories import (
    InMemoryJobTitleRepository,
    InMemoryPropertyTypeSectorRepository,
    InMemorySectorCatalog,
    InMemorySectorJobTitleRepository,
    InMemorySectorRepository,
)

IMPACT = OperationImpact(blocked=False, code=None, details={"effects": {}})


@dataclass
class Case:
    """Um servico com a avaliacao trocada por um espiao, que guarda os argumentos."""

    service: Any
    audit: InMemoryAuditTrail
    canceller: FakeInvitationCanceller
    permission: str
    preview: Callable[[Principal], OperationImpact]
    assessed: list[tuple[Any, ...]] = field(default_factory=list)

    def __post_init__(self) -> None:
        def assess(*args: Any) -> OperationImpact:
            self.assessed.append(args)
            return IMPACT

        removal = hasattr(self.service, "assess_removal")
        setattr(self.service, "assess_removal" if removal else "assess_inactivation", assess)


def _principal(permission: str, scope: str | None = None) -> Principal:
    return Principal(user_id="user-1", permissions=(GrantedPermission(permission, scope),))


def _property_case(property_id: str) -> Case:
    """Propriedades p-1 ativa e p-2 inativa."""

    ctx = build_context()
    for number in (1, 2):
        prop = Property(
            property_id=f"p-{number}",
            code=f"PRO-000{number}",
            data=property_data(document=f"4690519300012{number}"),
            created_at=FIXED_NOW,
            updated_at=FIXED_NOW,
        )
        ctx.repository.save(prop if number == 1 else prop.inactivate(FIXED_NOW), NO_HISTORY)

    return Case(
        ctx.service,
        ctx.audit,
        ctx.canceller,
        PROPERTIES_UPDATE,
        lambda principal: ctx.service.preview_inactivation(principal, property_id),
    )


def _save_sectors(repository: InMemorySectorRepository) -> InMemorySectorRepository:
    """Setores s-1 ativo e s-2 inativo."""

    for number in (1, 2):
        sector = Sector.new(
            f"s-{number}",
            f"Setor {number}",
            SectorType.OPERATIONAL,
            FIXED_NOW,
            code=f"SET-000{number}",
        )
        repository.save(sector, NO_HISTORY)
        if number == 2:
            repository.save(sector.inactivated(FIXED_NOW), NO_HISTORY)

    return repository


def _sector_case(sector_id: str) -> Case:
    ctx = build_sector_context()
    _save_sectors(ctx.repository)

    return Case(
        ctx.service,
        ctx.audit,
        ctx.canceller,
        SECTORS_UPDATE,
        lambda principal: ctx.service.preview_inactivation(principal, sector_id),
    )


def _job_title_case(job_title_id: str) -> Case:
    """Cargos 1 ativo e 2 inativo."""

    ctx = build_job_title_context()
    ctx.repository.save(make_job_title(1), NO_HISTORY)
    ctx.repository.save(make_job_title(2).inactivate(BASE_TIME), NO_HISTORY)

    return Case(
        ctx.service,
        ctx.audit,
        ctx.canceller,
        JOB_TITLES_UPDATE,
        lambda principal: ctx.service.preview_inactivation(principal, job_title_id),
    )


def _type_case(*sector_ids: str) -> Case:
    """A lista do tipo tem s-1, s-2 e s-3, nessa ordem."""

    repository = InMemoryPropertyTypeSectorRepository()
    repository.replace(PropertyType.HOTEL, ("s-1", "s-2", "s-3"), expected_version=1, history=NO_HISTORY)
    audit, canceller = InMemoryAuditTrail(), FakeInvitationCanceller()
    service = PropertyTypeSectorService(
        repository=repository,
        sector_catalog=InMemorySectorCatalog([]),
        audit_trail=audit,
        cancellations=build_cancellations(audit, canceller),
        history_recorder=history_recorder(),
    )

    return Case(
        service,
        audit,
        canceller,
        PROPERTY_TYPES_SECTORS_UPDATE,
        lambda principal: service.preview_removal(principal, PropertyType.HOTEL, sector_ids),
    )


def _list_case(sector_id: str, *job_title_ids: str) -> Case:
    """A lista do setor s-1 tem c-1, c-2 e c-3, nessa ordem."""

    repository = InMemorySectorJobTitleRepository()
    repository.replace("s-1", ("c-1", "c-2", "c-3"), expected_version=1, history=NO_HISTORY)
    audit, canceller = InMemoryAuditTrail(), FakeInvitationCanceller()
    service = SectorJobTitleService(
        repository=repository,
        sectors=_save_sectors(InMemorySectorRepository()),
        job_titles=InMemoryJobTitleRepository(),
        audit_trail=audit,
        cancellations=build_cancellations(audit, canceller),
        history_recorder=history_recorder(),
        link_counter=None,  # type: ignore[arg-type]
    )

    return Case(
        service,
        audit,
        canceller,
        SECTOR_JOB_TITLES_UPDATE,
        lambda principal: service.preview_removal(principal, sector_id, job_title_ids),
    )


CASES: dict[str, tuple[Callable[[], Case], tuple[Any, ...]]] = {
    "inactivateProperty": (lambda: _property_case("p-1"), ("p-1",)),
    "inactivateSector": (lambda: _sector_case("s-1"), ("s-1",)),
    "inactivateJobTitle": (lambda: _job_title_case("job-title-1"), ("job-title-1",)),
    "replacePropertyTypeSectors": (
        lambda: _type_case("s-3", "s-1", "s-3"),
        (PropertyType.HOTEL, ("s-1", "s-3")),
    ),
    "replaceSectorJobTitles": (
        lambda: _list_case("s-1", "c-3", "c-1", "c-3"),
        ("s-1", ("c-1", "c-3")),
    ),
}


@pytest.mark.parametrize("name", CASES)
def test_DevolveAAvaliacaoDaAcaoSemAuditarNemCancelar(name: str) -> None:
    """Nas retiradas, sem repetidos e na ordem da lista, como a acao confere."""

    build, arguments = CASES[name]
    case = build()

    assert case.preview(_principal(case.permission)) is IMPACT

    assert case.assessed == [arguments]
    assert list(case.audit.list_events()) == []
    assert case.canceller.requests == []


@pytest.mark.parametrize("scope", ["property", "sector"])
@pytest.mark.parametrize("name", CASES)
def test_SemAPermissaoIrrestritaDaAcaoNadaEAvaliado(name: str, scope: str) -> None:
    case = CASES[name][0]()

    without = Principal(user_id="user-1", permissions=())
    for principal in (without, _principal(case.permission, scope)):
        with pytest.raises(PermissionDeniedError) as denied:
            case.preview(principal)
        assert denied.value.required_permission == case.permission
    assert case.assessed == []


@pytest.mark.parametrize(
    ("build", "error"),
    [
        (lambda: _property_case("p-9"), PropertyNotFoundError),
        (lambda: _property_case("p-2"), PropertyAlreadyInactiveError),
        (lambda: _sector_case("s-9"), SectorNotFoundError),
        (lambda: _sector_case("s-2"), SectorAlreadyInactiveError),
        (lambda: _job_title_case("job-title-9"), JobTitleNotFoundError),
        (lambda: _job_title_case("job-title-2"), JobTitleAlreadyInactiveError),
        (lambda: _type_case("s-1", "s-9"), SectorsNotListedError),
        (lambda: _list_case("s-9", "c-1"), SectorNotFoundError),
        (lambda: _list_case("s-2", "c-1"), SectorAlreadyInactiveError),
        (lambda: _list_case("s-1", "c-1", "c-9"), JobTitlesNotListedError),
    ],
)
def test_AsRecusasVemAntesDaAvaliacao(build: Callable[[], Case], error: type[Exception]) -> None:
    case = build()

    with pytest.raises(error):
        case.preview(_principal(case.permission))

    assert case.assessed == []
