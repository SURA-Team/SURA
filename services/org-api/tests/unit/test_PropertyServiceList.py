from __future__ import annotations

import pytest
from property_fixtures import ADMIN, ServiceContext, principal_with, property_data

from org_api.application.errors import PermissionDeniedError
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.permissions import PROPERTIES_CREATE, PROPERTIES_READ


def _create_many(ctx: ServiceContext, amount: int) -> None:
    for index in range(amount):
        ctx.service.create(
            ADMIN,
            property_data(name=f"Hotel {index:02d}", document=f"{index + 1:014d}"),
        )


def test_ListDevolvePaginaComTotais(ctx: ServiceContext) -> None:
    _create_many(ctx, 5)

    result = ctx.service.list(ADMIN, page=2, page_size=2)

    assert [view.property.data.name for view in result.items] == ["Hotel 02", "Hotel 03"]
    assert (result.page, result.page_size, result.total_items, result.total_pages) == (
        2,
        2,
        5,
        3,
    )


def test_ListComPaginaAlemDaUltimaDevolveAUltimaPagina(ctx: ServiceContext) -> None:
    _create_many(ctx, 3)

    result = ctx.service.list(ADMIN, page=9, page_size=2)

    assert result.page == 2
    assert [view.property.data.name for view in result.items] == ["Hotel 02"]


def test_ListVaziaMantemAPaginaPedida(ctx: ServiceContext) -> None:
    result = ctx.service.list(ADMIN, page=3, page_size=10)

    assert result.items == ()
    assert (result.page, result.total_items, result.total_pages) == (3, 0, 0)


def test_ListTrazContagemQuandoOServicoDeUsuariosResponde(ctx: ServiceContext) -> None:
    _create_many(ctx, 1)
    ctx.counter.counts["property-1"] = 7

    [view] = ctx.service.list(ADMIN, page=1, page_size=10).items

    assert view.collaborators_count == 7


def test_ListContaAPaginaInteiraEmUmaUnicaConsulta(ctx: ServiceContext) -> None:
    _create_many(ctx, 3)
    ctx.counter.calls.clear()

    result = ctx.service.list(ADMIN, page=1, page_size=10)

    assert ctx.counter.calls == [[view.property.property_id for view in result.items]]


def test_ListSemServicoDeUsuariosSegueSemContagem(ctx: ServiceContext) -> None:
    _create_many(ctx, 2)
    ctx.counter.available = False

    result = ctx.service.list(ADMIN, page=1, page_size=10)

    assert len(result.items) == 2
    assert all(view.collaborators_count is None for view in result.items)


def test_ListOmiteInativas(ctx: ServiceContext) -> None:
    _create_many(ctx, 3)
    inactive = ctx.repository.get_by_document(f"{2:014d}")
    assert inactive is not None
    ctx.repository.save(inactive.inactivate(), NO_HISTORY)

    result = ctx.service.list(ADMIN, page=1, page_size=10)

    assert [view.property.data.name for view in result.items] == ["Hotel 00", "Hotel 02"]
    assert result.total_items == 2


def test_ListExigePermissaoDeLeitura(ctx: ServiceContext) -> None:
    with pytest.raises(PermissionDeniedError) as error:
        ctx.service.list(principal_with(PROPERTIES_CREATE), page=1, page_size=10)

    assert error.value.required_permission == PROPERTIES_READ


def test_ListSelectableOmiteInativaQueContinuaConsultavel(ctx: ServiceContext) -> None:
    _create_many(ctx, 2)
    inactive = ctx.repository.get_by_id("property-1")
    assert inactive is not None
    ctx.repository.save(inactive.inactivate(), NO_HISTORY)

    selectable = ctx.service.list_selectable(ADMIN)

    assert [prop.property_id for prop in selectable] == ["property-3"]
    assert ctx.service.get(ADMIN, "property-1").property.is_inactive is True
