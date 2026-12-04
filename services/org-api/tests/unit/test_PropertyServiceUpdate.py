from __future__ import annotations

import pytest
from property_fixtures import (
    ADMIN,
    ServiceContext,
    principal_with,
    property_data,
    property_update,
    update_current,
)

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
from org_api.domain.property import Property, PropertyStatus, PropertyType
from org_api.domain.property_managers import PropertyManagersInvalidError


def test_UpdateAlteraOsDadosEOProximoDetalheMostraAAlteracao(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())

    update_current(ctx, ADMIN, created.property.property_id, property_update(city="Londrina"))
    detail = ctx.service.get(ADMIN, created.property.property_id)

    assert detail.property.data.city == "Londrina"
    assert detail.property.created_at == created.property.created_at


def test_UpdateMantemOProprioCnpj(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())

    view = update_current(ctx, ADMIN, created.property.property_id, property_update(name="Novo"))

    assert view.property.data.name == "Novo"


def test_UpdateRecusaCnpjDeOutraPropriedade(ctx: ServiceContext) -> None:
    ctx.service.create(ADMIN, property_data(document="11111111000111"))
    second = ctx.service.create(ADMIN, property_data(document="22222222000122"))

    with pytest.raises(PropertyAlreadyExistsError):
        update_current(ctx, 
            ADMIN,
            second.property.property_id,
            property_update(document="11111111000111"),
        )


def test_UpdateRecusaPropriedadeInexistente(ctx: ServiceContext) -> None:
    with pytest.raises(PropertyNotFoundError):
        update_current(ctx, ADMIN, "property-x", property_update())


def test_UpdateExigePermissaoDeEdicao(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())

    with pytest.raises(PermissionDeniedError) as error:
        update_current(ctx, 
            principal_with(PROPERTIES_READ, PROPERTIES_CREATE),
            created.property.property_id,
            property_update(),
        )

    assert error.value.required_permission == PROPERTIES_UPDATE


def test_UpdateAlternaEntreAtivaEEmImplantacao(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())

    view = update_current(ctx, 
        ADMIN,
        created.property.property_id,
        property_update(status=PropertyStatus.IMPLEMENTATION),
    )

    assert view.property.status is PropertyStatus.IMPLEMENTATION


def test_UpdateSemSituacaoMantemAEmImplantacao(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data(status=PropertyStatus.IMPLEMENTATION))

    view = update_current(ctx, 
        ADMIN, created.property.property_id, property_update(status=None, name="Hotel Centro")
    )

    assert view.property.status is PropertyStatus.IMPLEMENTATION
    assert view.property.data.name == "Hotel Centro"


def test_UpdateSemSituacaoEditaPropriedadeInativaSemReativar(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())
    inactive: Property = created.property.inactivate()
    ctx.repository.save(inactive)

    view = update_current(ctx,
        ADMIN,
        inactive.property_id,
        property_update(status=None, name="Hotel Centro", managers=()),
    )

    assert view.property.status is PropertyStatus.INACTIVE
    assert view.property.data.name == "Hotel Centro"


def test_UpdateDePropriedadeInativaComResponsavelERecusado(ctx: ServiceContext) -> None:
    # Decisao de Eduardo Kipper de 2026-11-06 (TASK-ORG-056): a propriedade inativa nao
    # recebe responsavel pela edicao; para definir um, ela e reativada.
    created = ctx.service.create(ADMIN, property_data())
    inactive: Property = created.property.inactivate()
    ctx.repository.save(inactive)

    with pytest.raises(PropertyManagersInvalidError) as exc:
        update_current(ctx,
            ADMIN, inactive.property_id, property_update(status=None, name="Hotel Centro")
        )

    assert exc.value.field == "managers"
    assert ctx.repository.get_by_id(inactive.property_id).data.name == inactive.data.name


def test_UpdateNaoInativaPelaEdicao(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())

    with pytest.raises(InvalidStatusChangeError):
        update_current(ctx, 
            ADMIN,
            created.property.property_id,
            property_update(status=PropertyStatus.INACTIVE),
        )


def test_UpdateNaoReativaPelaEdicao(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())
    inactive: Property = created.property.inactivate()
    ctx.repository.save(inactive)

    with pytest.raises(InvalidStatusChangeError):
        update_current(ctx, ADMIN, inactive.property_id, property_update())


def test_UpdateRegistraEventoDeAuditoria(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())

    update_current(ctx, 
        ADMIN,
        created.property.property_id,
        property_update(city="Londrina"),
        correlation_id="corr-2",
    )

    events = ctx.audit.list_events()
    assert [event.action for event in events] == [
        AuditAction.PROPERTY_CREATED,
        AuditAction.PROPERTY_UPDATED,
    ]
    assert events[1].correlation_id == "corr-2"


def test_UpdatePreservaOTipoDefinidoNoCadastro(ctx: ServiceContext) -> None:
    """O tipo e imutavel depois do cadastro (revisao de 2026-10-05 do ADR-017)."""

    created = ctx.service.create(ADMIN, property_data(type=PropertyType.HEADQUARTERS))

    view = update_current(ctx, ADMIN, created.property.property_id, property_update(name="Sede"))

    assert view.property.data.type is PropertyType.HEADQUARTERS
    assert view.property.data.name == "Sede"
