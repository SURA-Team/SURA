"""Controle otimista na edicao e na inativacao de propriedade (TASK-ORG-002, ADR-017)."""

from __future__ import annotations

import pytest
from property_fixtures import (
    ADMIN,
    ServiceContext,
    inactivate_current,
    principal_with,
    property_data,
    property_update,
)

from org_api.application.errors import (
    PermissionDeniedError,
    PreconditionFailedError,
    PreconditionRequiredError,
    PropertyNotFoundError,
)
from org_api.domain.permissions import PROPERTIES_READ, PROPERTIES_UPDATE
from org_api.domain.property import PropertyStatus


def _created(ctx: ServiceContext) -> str:
    return ctx.service.create(ADMIN, property_data()).property.property_id


def test_PropriedadeCadastradaTemAVersaoUm(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())

    assert created.property.version == 1


def test_EdicaoComAVersaoAtualAplicaESobeAVersao(ctx: ServiceContext) -> None:
    property_id = _created(ctx)

    view = ctx.service.update(
        ADMIN, property_id, property_update(city="Londrina"), expected_version=1
    )

    assert view.property.version == 2
    assert view.property.data.city == "Londrina"
    assert ctx.repository.get_by_id(property_id).version == 2


def test_EdicaoSemIfMatchRetorna428ENadaMuda(ctx: ServiceContext) -> None:
    property_id = _created(ctx)

    with pytest.raises(PreconditionRequiredError):
        ctx.service.update(
            ADMIN, property_id, property_update(city="Londrina"), expected_version=None
        )

    stored = ctx.repository.get_by_id(property_id)
    assert (stored.version, stored.data.city) == (1, "Curitiba")


def test_EdicaoComVersaoDesatualizadaRetorna412ENadaMuda(ctx: ServiceContext) -> None:
    property_id = _created(ctx)
    ctx.service.update(ADMIN, property_id, property_update(city="Londrina"), expected_version=1)

    with pytest.raises(PreconditionFailedError):
        ctx.service.update(
            ADMIN, property_id, property_update(city="Maringa"), expected_version=1
        )

    stored = ctx.repository.get_by_id(property_id)
    assert (stored.version, stored.data.city) == (2, "Londrina")


def test_DuasEdicoesAPartirDaMesmaLeituraSoAPrimeiraPassa(ctx: ServiceContext) -> None:
    property_id = _created(ctx)
    lida = ctx.service.get(ADMIN, property_id).property.version

    primeira = ctx.service.update(
        ADMIN, property_id, property_update(city="Londrina"), expected_version=lida
    )
    with pytest.raises(PreconditionFailedError):
        ctx.service.update(
            ADMIN, property_id, property_update(city="Maringa"), expected_version=lida
        )

    assert ctx.repository.get_by_id(property_id) == primeira.property


def test_EdicaoComVersaoDeOutraPropriedadeOuInventadaRetorna412(ctx: ServiceContext) -> None:
    property_id = _created(ctx)

    for version in (0, 2, 99):
        with pytest.raises(PreconditionFailedError):
            ctx.service.update(
                ADMIN, property_id, property_update(), expected_version=version
            )


def test_InativacaoSemIfMatchRetorna428(ctx: ServiceContext) -> None:
    property_id = _created(ctx)

    with pytest.raises(PreconditionRequiredError):
        ctx.service.inactivate(ADMIN, property_id, expected_version=None)

    assert ctx.repository.get_by_id(property_id).status is PropertyStatus.ACTIVE


def test_InativacaoComVersaoDesatualizadaRetorna412(ctx: ServiceContext) -> None:
    property_id = _created(ctx)
    ctx.service.update(ADMIN, property_id, property_update(city="Londrina"), expected_version=1)

    with pytest.raises(PreconditionFailedError):
        ctx.service.inactivate(ADMIN, property_id, expected_version=1)

    assert ctx.repository.get_by_id(property_id).status is PropertyStatus.ACTIVE
    assert ctx.audit.list_events()[-1].action.value == "PropertyUpdated"


def test_InativacaoComVersaoAtualAplicaESobeAVersao(ctx: ServiceContext) -> None:
    property_id = _created(ctx)

    view = inactivate_current(ctx, ADMIN, property_id)

    assert view.property.version == 2
    assert view.property.status is PropertyStatus.INACTIVE


def test_SemIfMatchOPapelDePermissaoTemPrecedencia(ctx: ServiceContext) -> None:
    property_id = _created(ctx)

    with pytest.raises(PermissionDeniedError) as error:
        ctx.service.update(
            principal_with(PROPERTIES_READ), property_id, property_update(), expected_version=None
        )

    assert error.value.required_permission == PROPERTIES_UPDATE


def test_PropriedadeInexistenteRetorna404MesmoComIfMatch(ctx: ServiceContext) -> None:
    with pytest.raises(PropertyNotFoundError):
        ctx.service.update(ADMIN, "property-x", property_update(), expected_version=1)
    with pytest.raises(PropertyNotFoundError):
        ctx.service.inactivate(ADMIN, "property-x", expected_version=1)


def test_PropriedadeInexistenteSemIfMatchRetorna428(ctx: ServiceContext) -> None:
    with pytest.raises(PreconditionRequiredError):
        ctx.service.update(ADMIN, "property-x", property_update(), expected_version=None)


def test_ConsultaNaoMudaAVersao(ctx: ServiceContext) -> None:
    property_id = _created(ctx)

    ctx.service.get(ADMIN, property_id)
    ctx.service.list(ADMIN, page=1, page_size=20)

    assert ctx.repository.get_by_id(property_id).version == 1
