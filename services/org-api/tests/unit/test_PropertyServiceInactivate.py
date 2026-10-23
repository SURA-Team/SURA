from __future__ import annotations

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


def test_InactivateEncerraOResponsavelERegistraOHistoricoNaAuditoria(ctx: ServiceContext) -> None:
    # RN-ORG-21 e RN-ORG-23 (decisao de Eduardo Kipper de 2026-10-23, TASK-ORG-023).
    property_id = ctx.service.create(ADMIN, property_data(manager_id="user-10")).property.property_id

    view = inactivate_current(ctx, ADMIN, property_id, correlation_id="corr-4")

    assert view.property.data.manager_id is None
    stored = ctx.repository.get_by_id(property_id)
    assert stored is not None
    assert stored.data.manager_id is None
    event = ctx.audit.list_events()[-1]
    assert event.action is AuditAction.PROPERTY_INACTIVATED
    assert event.metadata == {
        "endedResponsibility": {
            "userId": "user-10",
            "scope": "property",
            "propertyId": property_id,
            "endedAt": FIXED_NOW.isoformat(),
            "origin": "inactivateProperty",
        }
    }


def test_InactivateSemResponsavelNaoRegistraEncerramento(ctx: ServiceContext) -> None:
    property_id = ctx.service.create(ADMIN, property_data(manager_id=None)).property.property_id

    inactivate_current(ctx, ADMIN, property_id)

    assert ctx.audit.list_events()[-1].metadata == {}


def test_InactivateRecusadaNaoEncerraOResponsavel(ctx: ServiceContext) -> None:
    property_id = _created_id(ctx)
    ctx.counter.counts[property_id] = 3

    with pytest.raises(PropertyHasLinkedUsersError):
        inactivate_current(ctx, ADMIN, property_id)

    stored = ctx.repository.get_by_id(property_id)
    assert stored is not None
    assert stored.data.manager_id == "user-10"
