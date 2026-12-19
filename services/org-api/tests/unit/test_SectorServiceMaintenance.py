"""Detalhe, edicao e inativacao de setor no caso de uso (TASK-ORG-009, ADR-017)."""

from __future__ import annotations

import pytest
from sector_fixtures import FIXED_NOW, SECTOR_ADMIN, SectorContext, sector_principal

from org_api.application.errors import (
    DependencyForbiddenError,
    DependencyUnavailableError,
    PermissionDeniedError,
    PreconditionFailedError,
    PreconditionRequiredError,
    SectorAlreadyExistsError,
    SectorHasLinkedUsersError,
    SectorNotFoundError,
)
from org_api.application.ports.sector_link_inspector import SectorBlockingLinks
from org_api.application.ports.structure_link_counter import (
    StructureLinkCountUnavailableError,
)
from org_api.domain.audit import AuditAction
from org_api.domain.permissions import SECTORS_CREATE, SECTORS_READ, SECTORS_UPDATE
from org_api.domain.sector import SectorAlreadyInactiveError, SectorStatus, SectorType


def _create(ctx: SectorContext, name: str = "Recepção") -> str:
    view = ctx.service.create(SECTOR_ADMIN, name, SectorType.OPERATIONAL, ())
    return view.sector.sector_id


def _update(ctx: SectorContext, sector_id: str, name: str, version: int | None = 1):
    return ctx.service.update(
        SECTOR_ADMIN,
        sector_id,
        name=name,
        sector_type=SectorType.SUPPORT,
        expected_version=version,
        correlation_id="corr-1",
    )


def test_GetDevolveOSetorAtivoOuInativo(sector_ctx: SectorContext) -> None:
    sector_id = _create(sector_ctx)
    sector_ctx.service.inactivate(SECTOR_ADMIN, sector_id, expected_version=1)

    view = sector_ctx.service.get(sector_principal(SECTORS_READ), sector_id)

    assert view.sector.status is SectorStatus.INACTIVE
    assert view.sector.presence == ()
    assert view.sector.version == 2


def test_GetDeSetorInexistenteLancaNotFound(sector_ctx: SectorContext) -> None:
    with pytest.raises(SectorNotFoundError):
        sector_ctx.service.get(SECTOR_ADMIN, "sector-inexistente")


def test_GetExigePermissaoDeLeitura(sector_ctx: SectorContext) -> None:
    sector_id = _create(sector_ctx)

    with pytest.raises(PermissionDeniedError) as error:
        sector_ctx.service.get(sector_principal(SECTORS_CREATE), sector_id)

    assert error.value.required_permission == SECTORS_READ


def test_UpdateTrocaNomeETipoIncrementaAVersaoEAudita(sector_ctx: SectorContext) -> None:
    sector_id = _create(sector_ctx)

    view = _update(sector_ctx, sector_id, "Recepção e Concierge")

    assert (view.sector.name, view.sector.type, view.sector.version) == (
        "Recepção e Concierge",
        SectorType.SUPPORT,
        2,
    )
    assert sector_ctx.repository.get_by_id(sector_id) == view.sector
    event = sector_ctx.audit.list_events()[-1]
    assert event.action is AuditAction.SECTOR_UPDATED
    assert (event.resource_id, event.user_id, event.correlation_id) == (
        sector_id,
        "user-1",
        "corr-1",
    )
    assert event.created_at == FIXED_NOW


def test_UpdateMantendoOProprioNomeEAceito(sector_ctx: SectorContext) -> None:
    sector_id = _create(sector_ctx)

    view = _update(sector_ctx, sector_id, "RECEPÇÃO")

    assert view.sector.name == "RECEPÇÃO"


@pytest.mark.parametrize("duplicate", ["Reservas", "RESERVAS", "reservas"])
def test_UpdateComNomeDeOutroSetorLancaAlreadyExists(
    sector_ctx: SectorContext,
    duplicate: str,
) -> None:
    sector_id = _create(sector_ctx)
    _create(sector_ctx, "Reservas")

    with pytest.raises(SectorAlreadyExistsError):
        _update(sector_ctx, sector_id, duplicate)

    stored = sector_ctx.repository.get_by_id(sector_id)
    assert stored is not None
    assert (stored.name, stored.version) == ("Recepção", 1)


def test_UpdateSemIfMatchLancaPreconditionRequired(sector_ctx: SectorContext) -> None:
    sector_id = _create(sector_ctx)

    with pytest.raises(PreconditionRequiredError):
        _update(sector_ctx, sector_id, "Reservas", version=None)


def test_UpdateComVersaoDesatualizadaLancaPreconditionFailed(sector_ctx: SectorContext) -> None:
    sector_id = _create(sector_ctx)
    _update(sector_ctx, sector_id, "Reservas", version=1)

    with pytest.raises(PreconditionFailedError):
        _update(sector_ctx, sector_id, "Governança", version=1)

    stored = sector_ctx.repository.get_by_id(sector_id)
    assert stored is not None
    assert stored.name == "Reservas"


def test_UpdateDeSetorInexistenteLancaNotFound(sector_ctx: SectorContext) -> None:
    with pytest.raises(SectorNotFoundError):
        _update(sector_ctx, "sector-inexistente", "Reservas")


@pytest.mark.parametrize(
    "operation",
    [
        lambda ctx, principal, sector_id: ctx.service.update(
            principal, sector_id, "Reservas", SectorType.SUPPORT, expected_version=1
        ),
        lambda ctx, principal, sector_id: ctx.service.inactivate(
            principal, sector_id, expected_version=1
        ),
    ],
    ids=["edicao", "inativacao"],
)
def test_EdicaoEInativacaoExigemPermissaoDeEdicao(sector_ctx: SectorContext, operation) -> None:
    sector_id = _create(sector_ctx)

    with pytest.raises(PermissionDeniedError) as error:
        operation(sector_ctx, sector_principal(SECTORS_READ, SECTORS_CREATE), sector_id)

    assert error.value.required_permission == SECTORS_UPDATE


def test_InactivateInativaOSetorEAudita(sector_ctx: SectorContext) -> None:
    sector_id = _create(sector_ctx)

    view = sector_ctx.service.inactivate(
        SECTOR_ADMIN,
        sector_id,
        expected_version=1,
        correlation_id="corr-2",
    )

    assert (view.sector.status, view.sector.version) == (SectorStatus.INACTIVE, 2)
    event = sector_ctx.audit.list_events()[-1]
    assert (event.action, event.resource_id, event.correlation_id) == (
        AuditAction.SECTOR_INACTIVATED,
        sector_id,
        "corr-2",
    )


@pytest.mark.parametrize("pending", [0, 3])
def test_InactivateDeSetorVinculadoATipoERecusada(
    sector_ctx: SectorContext, pending: int
) -> None:
    sector_id = _create(sector_ctx)
    sector_ctx.links.links[sector_id] = SectorBlockingLinks(
        property_types=("hotel",),
        linked_users_count=700,
        pending_invitations_count=pending,
        job_titles_count=pending,
    )

    with pytest.raises(SectorHasLinkedUsersError) as error:
        sector_ctx.service.inactivate(SECTOR_ADMIN, sector_id, expected_version=1)

    assert error.value.details == {
        "propertyTypes": ["hotel"],
        "effects": {"pendingInvitationsCount": pending, "removedJobTitlesCount": pending},
    }
    stored = sector_ctx.repository.get_by_id(sector_id)
    assert stored is not None
    assert stored.status is SectorStatus.ACTIVE
    assert [event.action for event in sector_ctx.audit.list_events()] == [
        AuditAction.SECTOR_CREATED
    ]


def test_InactivateNaoEBloqueadaPorUsuariosConvitesNemCargos(
    sector_ctx: SectorContext,
) -> None:
    # ADR-052: so o vinculo com tipo de propriedade bloqueia.
    sector_id = _create(sector_ctx)
    sector_ctx.links.links[sector_id] = SectorBlockingLinks(
        linked_users_count=700, pending_invitations_count=3, job_titles_count=2
    )

    view = sector_ctx.service.inactivate(SECTOR_ADMIN, sector_id, expected_version=1)

    assert view.sector.status is SectorStatus.INACTIVE


def _links_falham(
    sector_ctx: SectorContext, monkeypatch: pytest.MonkeyPatch, cause: Exception | None
) -> None:
    def falhar(sector_id: str) -> SectorBlockingLinks:
        del sector_id
        raise StructureLinkCountUnavailableError from cause

    monkeypatch.setattr(sector_ctx.links, "find_blocking_links", falhar)


def test_InactivateSemServicoDeUsuariosEImpedida(
    sector_ctx: SectorContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    sector_id = _create(sector_ctx)
    _links_falham(sector_ctx, monkeypatch, None)

    with pytest.raises(DependencyUnavailableError):
        sector_ctx.service.inactivate(SECTOR_ADMIN, sector_id, expected_version=1)

    stored = sector_ctx.repository.get_by_id(sector_id)
    assert stored is not None
    assert stored.status is SectorStatus.ACTIVE


def test_InactivateRepassaO403DoServicoDeUsuarios(
    sector_ctx: SectorContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    sector_id = _create(sector_ctx)
    _links_falham(sector_ctx, monkeypatch, DependencyForbiddenError("users.links.read"))

    with pytest.raises(PermissionDeniedError) as error:
        sector_ctx.service.inactivate(SECTOR_ADMIN, sector_id, expected_version=1)

    assert error.value.required_permission == "users.links.read"


def test_InactivateDeSetorJaInativoLancaAlreadyInactive(sector_ctx: SectorContext) -> None:
    sector_id = _create(sector_ctx)
    sector_ctx.service.inactivate(SECTOR_ADMIN, sector_id, expected_version=1)

    with pytest.raises(SectorAlreadyInactiveError):
        sector_ctx.service.inactivate(SECTOR_ADMIN, sector_id, expected_version=2)


def test_InactivateSemIfMatchOuComVersaoDesatualizada(sector_ctx: SectorContext) -> None:
    sector_id = _create(sector_ctx)

    with pytest.raises(PreconditionRequiredError):
        sector_ctx.service.inactivate(SECTOR_ADMIN, sector_id, expected_version=None)

    with pytest.raises(PreconditionFailedError):
        sector_ctx.service.inactivate(SECTOR_ADMIN, sector_id, expected_version=7)


def test_ListNaoDevolveSetoresInativos(sector_ctx: SectorContext) -> None:
    sector_id = _create(sector_ctx)
    _create(sector_ctx, "Reservas")
    sector_ctx.service.inactivate(SECTOR_ADMIN, sector_id, expected_version=1)

    result = sector_ctx.service.list(SECTOR_ADMIN, page=1, page_size=10)

    assert [view.sector.name for view in result.items] == ["Reservas"]
    assert result.total_items == 1
