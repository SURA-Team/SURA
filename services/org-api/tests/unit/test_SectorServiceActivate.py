"""Reativacao de setor no caso de uso (`activateSector`, TASK-ORG-023, ADR-017)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from sector_fixtures import FIXED_NOW, SECTOR_ADMIN, SectorContext, sector_principal

from org_api.application.errors import (
    PermissionDeniedError,
    PreconditionFailedError,
    PreconditionRequiredError,
    SectorNotFoundError,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.audit import AuditAction
from org_api.domain.permissions import SECTORS_CREATE, SECTORS_READ, SECTORS_UPDATE
from org_api.domain.property import PropertyType
from org_api.domain.sector import (
    Sector,
    SectorAlreadyActiveError,
    SectorStatus,
    SectorType,
)


def _inactive_sector(ctx: SectorContext) -> str:
    """Cria e inativa um setor; ele fica na versao 2."""

    sector_id = ctx.service.create(SECTOR_ADMIN, "Recepção", SectorType.OPERATIONAL).sector.sector_id
    ctx.service.inactivate(SECTOR_ADMIN, sector_id, expected_version=1)
    return sector_id


def test_DominioReativaOSetorEIncrementaAVersao() -> None:
    later = datetime(2026, 10, 23, 9, 0, tzinfo=UTC)
    inactive = Sector.new(
        "sector-1", "Recepção", SectorType.OPERATIONAL, FIXED_NOW, code="SET-0001"
    ).inactivated(FIXED_NOW)

    active = inactive.activated(later)

    assert (active.status, active.version, active.updated_at) == (SectorStatus.ACTIVE, 3, later)
    assert (active.code, active.name, active.created_at) == ("SET-0001", "Recepção", FIXED_NOW)


def test_DominioRecusaReativarSetorAtivo() -> None:
    active = Sector.new("sector-1", "Recepção", SectorType.OPERATIONAL, FIXED_NOW, code="SET-0001")

    with pytest.raises(SectorAlreadyActiveError):
        active.activated(FIXED_NOW)


def test_ActivateReativaOSetorGravaEAudita(sector_ctx: SectorContext) -> None:
    sector_id = _inactive_sector(sector_ctx)

    view = sector_ctx.service.activate(
        SECTOR_ADMIN, sector_id, expected_version=2, correlation_id="corr-9"
    )

    assert (view.sector.status, view.sector.version) == (SectorStatus.ACTIVE, 3)
    assert sector_ctx.repository.get_by_id(sector_id) == view.sector
    event = sector_ctx.audit.list_events()[-1]
    assert (event.action, event.resource_type, event.resource_id) == (
        AuditAction.SECTOR_ACTIVATED,
        "sector",
        sector_id,
    )
    assert (event.user_id, event.correlation_id, event.created_at) == (
        "user-1",
        "corr-9",
        FIXED_NOW,
    )


def test_ActivateNaoDevolveOSetorANenhumTipoDePropriedade(sector_ctx: SectorContext) -> None:
    # RN-ORG-71: o setor saiu do tipo antes de ser inativado e nao volta a ele.
    sector_id = sector_ctx.service.create(
        SECTOR_ADMIN, "Recepção", SectorType.OPERATIONAL
    ).sector.sector_id
    sector_ctx.type_sectors.replace(PropertyType.HOTEL, (sector_id,), expected_version=1, history=NO_HISTORY)
    sector_ctx.type_sectors.replace(PropertyType.HOTEL, (), expected_version=2, history=NO_HISTORY)
    sector_ctx.service.inactivate(SECTOR_ADMIN, sector_id, expected_version=1)

    view = sector_ctx.service.activate(SECTOR_ADMIN, sector_id, expected_version=2)

    assert view.sector.presence == ()
    assert view.properties_count == 0
    assert sector_ctx.type_sectors.types_of_sector(sector_id) == ()
    assert sector_ctx.type_sectors.get(PropertyType.HOTEL).sector_ids == ()


def test_ActivateDeSetorAtivoLancaAlreadyActiveSemAlterar(sector_ctx: SectorContext) -> None:
    sector_id = sector_ctx.service.create(
        SECTOR_ADMIN, "Recepção", SectorType.OPERATIONAL
    ).sector.sector_id

    with pytest.raises(SectorAlreadyActiveError):
        sector_ctx.service.activate(SECTOR_ADMIN, sector_id, expected_version=1)

    stored = sector_ctx.repository.get_by_id(sector_id)
    assert stored is not None
    assert stored.version == 1
    assert [event.action for event in sector_ctx.audit.list_events()] == [
        AuditAction.SECTOR_CREATED
    ]


def test_ActivateExigePermissaoDeEdicao(sector_ctx: SectorContext) -> None:
    sector_id = _inactive_sector(sector_ctx)

    with pytest.raises(PermissionDeniedError) as error:
        sector_ctx.service.activate(
            sector_principal(SECTORS_READ, SECTORS_CREATE), sector_id, expected_version=2
        )

    assert error.value.required_permission == SECTORS_UPDATE
    stored = sector_ctx.repository.get_by_id(sector_id)
    assert stored is not None
    assert stored.status is SectorStatus.INACTIVE


def test_ActivateDeSetorInexistenteLancaNotFound(sector_ctx: SectorContext) -> None:
    with pytest.raises(SectorNotFoundError):
        sector_ctx.service.activate(SECTOR_ADMIN, "sector-inexistente", expected_version=1)


def test_ActivateSemIfMatchOuComVersaoDesatualizada(sector_ctx: SectorContext) -> None:
    sector_id = _inactive_sector(sector_ctx)

    with pytest.raises(PreconditionRequiredError):
        sector_ctx.service.activate(SECTOR_ADMIN, sector_id, expected_version=None)

    with pytest.raises(PreconditionFailedError):
        sector_ctx.service.activate(SECTOR_ADMIN, sector_id, expected_version=1)

    stored = sector_ctx.repository.get_by_id(sector_id)
    assert stored is not None
    assert (stored.status, stored.version) == (SectorStatus.INACTIVE, 2)


def test_SetorReativadoVoltaAListagem(sector_ctx: SectorContext) -> None:
    sector_id = _inactive_sector(sector_ctx)

    sector_ctx.service.activate(SECTOR_ADMIN, sector_id, expected_version=2)

    result = sector_ctx.service.list(SECTOR_ADMIN, page=1, page_size=10)
    assert [view.sector.sector_id for view in result.items] == [sector_id]
