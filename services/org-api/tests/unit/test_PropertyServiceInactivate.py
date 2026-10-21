from __future__ import annotations

import pytest
from property_fixtures import (
    ADMIN,
    ServiceContext,
    inactivate_current,
    principal_with,
    property_data,
)

from org_api.application.errors import (
    DependencyUnavailableError,
    PermissionDeniedError,
    PropertyHasLinkedUsersError,
    PropertyNotFoundError,
)
from org_api.domain.audit import AuditAction
from org_api.domain.permissions import (
    PROPERTIES_CREATE,
    PROPERTIES_READ,
    PROPERTIES_UPDATE,
)
from org_api.domain.property import PropertyAlreadyInactiveError


def _created_id(ctx: ServiceContext) -> str:
    return ctx.service.create(ADMIN, property_data()).property.property_id


def test_InactivateSemUsuariosDeVinculoAtivoInativaAPropriedade(ctx: ServiceContext) -> None:
    property_id = _created_id(ctx)

    view = inactivate_current(ctx, ADMIN, property_id, correlation_id="corr-3")

    assert view.property.is_inactive is True
    assert ctx.service.get(ADMIN, property_id).property.is_inactive is True
    assert ctx.audit.list_events()[-1].action is AuditAction.PROPERTY_INACTIVATED
    assert ctx.audit.list_events()[-1].correlation_id == "corr-3"


def test_InactivateComUsuariosDeVinculoAtivoInformaAQuantidade(ctx: ServiceContext) -> None:
    property_id = _created_id(ctx)
    ctx.counter.counts[property_id] = 120

    with pytest.raises(PropertyHasLinkedUsersError) as error:
        inactivate_current(ctx, ADMIN, property_id)

    assert error.value.linked_users_count == 120
    assert ctx.service.get(ADMIN, property_id).property.is_inactive is False


def test_InactivateDePropriedadeJaInativaERecusada(ctx: ServiceContext) -> None:
    property_id = _created_id(ctx)
    inactivate_current(ctx, ADMIN, property_id)

    with pytest.raises(PropertyAlreadyInactiveError):
        inactivate_current(ctx, ADMIN, property_id)


def test_InactivateSemServicoDeUsuariosEImpedida(ctx: ServiceContext) -> None:
    property_id = _created_id(ctx)
    ctx.counter.available = False

    with pytest.raises(DependencyUnavailableError):
        inactivate_current(ctx, ADMIN, property_id)

    assert ctx.service.get(ADMIN, property_id).property.is_inactive is False
    assert ctx.audit.list_events()[-1].action is AuditAction.PROPERTY_CREATED


def test_InactivateRecusaPropriedadeInexistente(ctx: ServiceContext) -> None:
    with pytest.raises(PropertyNotFoundError):
        inactivate_current(ctx, ADMIN, "property-x")


def test_InactivateExigePermissaoDeEdicao(ctx: ServiceContext) -> None:
    property_id = _created_id(ctx)

    with pytest.raises(PermissionDeniedError) as error:
        inactivate_current(ctx, principal_with(PROPERTIES_READ, PROPERTIES_CREATE), property_id)

    assert error.value.required_permission == PROPERTIES_UPDATE


def test_InactivateConsultaOServicoDeUsuariosSemUsarOCache(ctx: ServiceContext) -> None:
    property_id = _created_id(ctx)

    inactivate_current(ctx, ADMIN, property_id)

    assert ctx.counter.cache_uses[-1] is False
