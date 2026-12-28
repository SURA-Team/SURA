from __future__ import annotations

from dataclasses import replace

import pytest
from property_fixtures import (
    ADMIN,
    FIXED_NOW,
    P2_MANAGERS,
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
from org_api.application.history_recorder import NO_HISTORY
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
    ctx.counter.pending_invitations[property_id] = 4

    with pytest.raises(PropertyHasLinkedUsersError) as error:
        inactivate_current(ctx, ADMIN, property_id)

    assert error.value.details == {
        "linkedUsersCount": 120,
        "effects": {"pendingInvitationsCount": 4},
    }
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

    assert ctx.counter.link_calls == [[property_id]]


def test_InactivateNaoEBloqueadaPorConvitesPendentes(ctx: ServiceContext) -> None:
    # ADR-052: o convite nao bloqueia.
    property_id = _created_id(ctx)
    ctx.counter.pending_invitations[property_id] = 2

    assert inactivate_current(ctx, ADMIN, property_id).property.is_inactive is True


def test_InactivateEncerraTodosOsResponsaveisERegistraNaAuditoria(ctx: ServiceContext) -> None:
    # RN-ORG-21, RN-ORG-23 e RN-ORG-40 (TASK-ORG-023; SPEC-013, T035): a inativacao
    # apaga a lista e audita o encerramento de cada responsavel.
    property_id = ctx.service.create(ADMIN, property_data(managers=P2_MANAGERS)).property.property_id

    view = inactivate_current(ctx, ADMIN, property_id, correlation_id="corr-4")

    assert view.property.data.managers == ()
    stored = ctx.repository.get_by_id(property_id)
    assert stored is not None
    assert stored.data.managers == ()
    event = ctx.audit.list_events()[-1]
    assert event.action is AuditAction.PROPERTY_INACTIVATED
    assert event.metadata == {
        "endedResponsibilities": [
            {
                "userId": user_id,
                "primary": primary,
                "scope": "property",
                "propertyId": property_id,
                "endedAt": FIXED_NOW.isoformat(),
                "origin": "inactivateProperty",
            }
            for user_id, primary in (("user-10", True), ("user-20", False))
        ],
        # SPEC-010, D13: somados ao encerramento dos responsaveis.
        "operationKey": "operation-1",
        "cancelledInvitationsCount": 0,
    }


def test_InactivateSemResponsavelNaoRegistraEncerramento(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data()).property
    # Propriedade antiga, gravada sem responsavel antes da regra.
    ctx.repository.save(created.with_data(replace(created.data, managers=())), NO_HISTORY)
    property_id = created.property_id

    inactivate_current(ctx, ADMIN, property_id)

    assert "endedResponsibilities" not in ctx.audit.list_events()[-1].metadata


def test_InactivateRecusadaNaoEncerraOResponsavel(ctx: ServiceContext) -> None:
    property_id = _created_id(ctx)
    ctx.counter.counts[property_id] = 3

    with pytest.raises(PropertyHasLinkedUsersError):
        inactivate_current(ctx, ADMIN, property_id)

    stored = ctx.repository.get_by_id(property_id)
    assert stored is not None
    assert stored.data.primary_manager_id == "user-10"
