from __future__ import annotations

import pytest
from property_fixtures import (
    ADMIN,
    FIXED_NOW,
    ServiceContext,
    principal_with,
    property_data,
)

from org_api.application.errors import (
    PermissionDeniedError,
    PropertyAlreadyExistsError,
    PropertyNotFoundError,
)
from org_api.domain.audit import AuditAction, AuditCategory
from org_api.domain.permissions import (
    PROPERTIES_CREATE,
    PROPERTIES_READ,
    PROPERTIES_UPDATE,
)
from org_api.domain.property import PropertyStatus


def test_CreateCadastraPropriedadeComCnpjInedito(ctx: ServiceContext) -> None:
    view = ctx.service.create(ADMIN, property_data(), correlation_id="corr-1")

    assert view.property.property_id == "property-1"
    assert view.property.created_at == FIXED_NOW
    assert ctx.repository.get_by_id("property-1") == view.property


def test_CreateRecusaCnpjJaCadastrado(ctx: ServiceContext) -> None:
    ctx.service.create(ADMIN, property_data())

    with pytest.raises(PropertyAlreadyExistsError):
        ctx.service.create(ADMIN, property_data(name="Outra"))


def test_CreateExigePermissaoDeCadastro(ctx: ServiceContext) -> None:
    with pytest.raises(PermissionDeniedError) as error:
        ctx.service.create(principal_with(PROPERTIES_READ), property_data())

    assert error.value.required_permission == PROPERTIES_CREATE
    assert ctx.audit.list_events() == []


def test_CreateDePropriedadeInativaExigeTambemPermissaoDeInativacao(
    ctx: ServiceContext,
) -> None:
    with pytest.raises(PermissionDeniedError) as error:
        ctx.service.create(
            principal_with(PROPERTIES_CREATE),
            property_data(status=PropertyStatus.INACTIVE),
        )

    assert error.value.required_permission == PROPERTIES_UPDATE


def test_CreateRegistraEventoDeAuditoria(ctx: ServiceContext) -> None:
    view = ctx.service.create(ADMIN, property_data(), correlation_id="corr-1")

    [event] = ctx.audit.list_events()
    assert event.action is AuditAction.PROPERTY_CREATED
    assert event.category is AuditCategory.REGISTRATION_CHANGES
    assert event.resource_id == view.property.property_id
    assert event.user_id == "user-1"
    assert event.correlation_id == "corr-1"


def test_GetDevolveAPropriedadeComContagemDeColaboradores(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())
    ctx.counter.counts["property-1"] = 12

    view = ctx.service.get(ADMIN, created.property.property_id)

    assert view.property == created.property
    assert view.collaborators_count == 12
    assert view.job_titles_count == 0


def test_GetSemServicoDeUsuariosDevolveAPropriedadeSemContagem(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())
    ctx.counter.available = False

    view = ctx.service.get(ADMIN, created.property.property_id)

    assert view.property == created.property
    assert view.collaborators_count is None


def test_GetRecusaPropriedadeInexistente(ctx: ServiceContext) -> None:
    with pytest.raises(PropertyNotFoundError):
        ctx.service.get(ADMIN, "property-x")


def test_GetExigePermissaoDeLeitura(ctx: ServiceContext) -> None:
    with pytest.raises(PermissionDeniedError) as error:
        ctx.service.get(principal_with(PROPERTIES_CREATE), "property-1")

    assert error.value.required_permission == PROPERTIES_READ
