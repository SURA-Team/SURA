from __future__ import annotations

import pytest
from property_fixtures import ADMIN, ServiceContext, principal_with, property_data

from org_api.application.errors import (
    InvalidStatusChangeError,
    PermissionDeniedError,
    PropertyAlreadyExistsError,
    PropertyNotFoundError,
)
from org_api.domain.audit import AuditAction
from org_api.domain.permissions import (
    PROPERTIES_CREATE,
    PROPERTIES_READ,
    PROPERTIES_UPDATE,
)
from org_api.domain.property import Property, PropertyStatus


def test_UpdateAlteraOsDadosEOProximoDetalheMostraAAlteracao(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())

    ctx.service.update(ADMIN, created.property.property_id, property_data(city="Londrina"))
    detail = ctx.service.get(ADMIN, created.property.property_id)

    assert detail.property.data.city == "Londrina"
    assert detail.property.created_at == created.property.created_at


def test_UpdateMantemOProprioCnpj(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())

    view = ctx.service.update(ADMIN, created.property.property_id, property_data(name="Novo"))

    assert view.property.data.name == "Novo"


def test_UpdateRecusaCnpjDeOutraPropriedade(ctx: ServiceContext) -> None:
    ctx.service.create(ADMIN, property_data(document="11111111000111"))
    second = ctx.service.create(ADMIN, property_data(document="22222222000122"))

    with pytest.raises(PropertyAlreadyExistsError):
        ctx.service.update(
            ADMIN,
            second.property.property_id,
            property_data(document="11111111000111"),
        )


def test_UpdateRecusaPropriedadeInexistente(ctx: ServiceContext) -> None:
    with pytest.raises(PropertyNotFoundError):
        ctx.service.update(ADMIN, "property-x", property_data())


def test_UpdateExigePermissaoDeEdicao(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())

    with pytest.raises(PermissionDeniedError) as error:
        ctx.service.update(
            principal_with(PROPERTIES_READ, PROPERTIES_CREATE),
            created.property.property_id,
            property_data(),
        )

    assert error.value.required_permission == PROPERTIES_UPDATE


def test_UpdateAlternaEntreAtivaEEmImplantacao(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())

    view = ctx.service.update(
        ADMIN,
        created.property.property_id,
        property_data(status=PropertyStatus.IMPLEMENTATION),
    )

    assert view.property.status is PropertyStatus.IMPLEMENTATION


def test_UpdateNaoInativaPelaEdicao(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())

    with pytest.raises(InvalidStatusChangeError):
        ctx.service.update(
            ADMIN,
            created.property.property_id,
            property_data(status=PropertyStatus.INACTIVE),
        )


def test_UpdateNaoReativaPelaEdicao(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())
    inactive: Property = created.property.inactivate()
    ctx.repository.save(inactive)

    with pytest.raises(InvalidStatusChangeError):
        ctx.service.update(ADMIN, inactive.property_id, property_data())


def test_UpdateRegistraEventoDeAuditoria(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())

    ctx.service.update(
        ADMIN,
        created.property.property_id,
        property_data(city="Londrina"),
        correlation_id="corr-2",
    )

    events = ctx.audit.list_events()
    assert [event.action for event in events] == [
        AuditAction.PROPERTY_CREATED,
        AuditAction.PROPERTY_UPDATED,
    ]
    assert events[1].correlation_id == "corr-2"
