"""Reativacao de propriedade no caso de uso (`activateProperty`, TASK-ORG-023, ADR-017)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from property_fixtures import (
    ADMIN,
    FIXED_NOW,
    ServiceContext,
    inactivate_current,
    principal_with,
    property_data,
)

from org_api.application.errors import (
    PermissionDeniedError,
    PreconditionFailedError,
    PreconditionRequiredError,
    PropertyNotFoundError,
)
from org_api.domain.audit import AuditAction
from org_api.domain.permissions import (
    PROPERTIES_CREATE,
    PROPERTIES_READ,
    PROPERTIES_UPDATE,
)
from org_api.domain.property import (
    Property,
    PropertyNotInactiveError,
    PropertyStatus,
)


def _inactive_property(ctx: ServiceContext, **overrides: object) -> str:
    """Cria e inativa uma propriedade; ela fica na versao 2."""

    property_id = ctx.service.create(ADMIN, property_data(**overrides)).property.property_id
    inactivate_current(ctx, ADMIN, property_id)
    return property_id


def _activate(ctx: ServiceContext, property_id: str, version: int | None = 2, **kwargs: object):
    return ctx.service.activate(
        kwargs.pop("principal", ADMIN),  # type: ignore[arg-type]
        property_id,
        manager_id=kwargs.pop("manager_id", "user-20"),  # type: ignore[arg-type]
        expected_version=version,
        **kwargs,  # type: ignore[arg-type]
    )


def test_DominioReativaComoAtivaComONovoResponsavel() -> None:
    later = datetime(2026, 10, 23, 9, 0, tzinfo=UTC)
    inactive = Property(
        property_id="property-1",
        code="PRO-0001",
        data=property_data(status=PropertyStatus.INACTIVE, manager_id="user-10"),
        created_at=FIXED_NOW,
        updated_at=FIXED_NOW,
        version=2,
    )

    active = inactive.activate("user-20", updated_at=later)

    assert (active.status, active.data.manager_id) == (PropertyStatus.ACTIVE, "user-20")
    assert (active.version, active.updated_at, active.code) == (3, later, "PRO-0001")


@pytest.mark.parametrize("status", [PropertyStatus.ACTIVE, PropertyStatus.IMPLEMENTATION])
def test_DominioRecusaReativarPropriedadeQueNaoEstaInativa(status: PropertyStatus) -> None:
    prop = Property(
        property_id="property-1",
        code="PRO-0001",
        data=property_data(status=status),
        created_at=FIXED_NOW,
        updated_at=FIXED_NOW,
    )

    with pytest.raises(PropertyNotInactiveError):
        prop.activate("user-20")


@pytest.mark.parametrize("status", [PropertyStatus.ACTIVE, PropertyStatus.IMPLEMENTATION])
def test_ActivateVoltaSempreComoAtivaGravaEAudita(
    ctx: ServiceContext, status: PropertyStatus
) -> None:
    # A propriedade inativada a partir de `implementation` tambem volta como `active`.
    property_id = _inactive_property(ctx, status=status)

    view = _activate(ctx, property_id, correlation_id="corr-7")

    assert view.property.status is PropertyStatus.ACTIVE
    assert view.property.data.manager_id == "user-20"
    assert view.property.version == 3
    assert ctx.repository.get_by_id(property_id) == view.property
    event = ctx.audit.list_events()[-1]
    assert (event.action, event.resource_type, event.resource_id) == (
        AuditAction.PROPERTY_ACTIVATED,
        "property",
        property_id,
    )
    assert (event.user_id, event.correlation_id, event.created_at) == (
        "user-1",
        "corr-7",
        FIXED_NOW,
    )


def test_ActivateNaoRestauraOResponsavelAnterior(ctx: ServiceContext) -> None:
    property_id = _inactive_property(ctx, manager_id="user-10")

    view = _activate(ctx, property_id, manager_id="user-30")

    assert view.property.data.manager_id == "user-30"
    stored = ctx.repository.get_by_id(property_id)
    assert stored is not None
    assert stored.data.manager_id == "user-30"


def test_ActivatePreservaOsDemaisDados(ctx: ServiceContext) -> None:
    property_id = _inactive_property(ctx)
    before = ctx.repository.get_by_id(property_id)
    assert before is not None

    view = _activate(ctx, property_id)

    assert view.property.data.name == before.data.name
    assert view.property.data.document == before.data.document
    assert view.property.data.type is before.data.type
    assert view.property.code == before.code


@pytest.mark.parametrize("status", [PropertyStatus.ACTIVE, PropertyStatus.IMPLEMENTATION])
def test_ActivateDePropriedadeNaoInativaLancaNotInactiveSemAlterar(
    ctx: ServiceContext, status: PropertyStatus
) -> None:
    property_id = ctx.service.create(ADMIN, property_data(status=status)).property.property_id

    with pytest.raises(PropertyNotInactiveError):
        _activate(ctx, property_id, version=1)

    stored = ctx.repository.get_by_id(property_id)
    assert stored is not None
    assert (stored.status, stored.version, stored.data.manager_id) == (status, 1, "user-10")
    assert ctx.audit.list_events()[-1].action is AuditAction.PROPERTY_CREATED


def test_ActivateExigePermissaoDeEdicao(ctx: ServiceContext) -> None:
    property_id = _inactive_property(ctx)

    with pytest.raises(PermissionDeniedError) as error:
        _activate(ctx, property_id, principal=principal_with(PROPERTIES_READ, PROPERTIES_CREATE))

    assert error.value.required_permission == PROPERTIES_UPDATE
    stored = ctx.repository.get_by_id(property_id)
    assert stored is not None
    assert stored.is_inactive is True


def test_ActivateDePropriedadeInexistenteLancaNotFound(ctx: ServiceContext) -> None:
    with pytest.raises(PropertyNotFoundError):
        _activate(ctx, "property-x", version=1)


def test_ActivateSemIfMatchOuComVersaoDesatualizada(ctx: ServiceContext) -> None:
    property_id = _inactive_property(ctx)

    with pytest.raises(PreconditionRequiredError):
        _activate(ctx, property_id, version=None)

    with pytest.raises(PreconditionFailedError):
        _activate(ctx, property_id, version=1)

    stored = ctx.repository.get_by_id(property_id)
    assert stored is not None
    assert (stored.is_inactive, stored.version) == (True, 2)


def test_PropertyReativadaVoltaAListagemPadrao(ctx: ServiceContext) -> None:
    property_id = _inactive_property(ctx)

    _activate(ctx, property_id)

    result = ctx.service.list(ADMIN, page=1, page_size=10)
    assert [view.property.property_id for view in result.items] == [property_id]
