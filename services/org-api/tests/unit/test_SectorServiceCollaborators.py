"""`collaboratorsCount` dos setores e ranking de presenca (TASK-ORG-026).

Com o Servico de Usuarios fora do ar, o campo vem None (null na resposta), e o ranking com
`metric=collaborators` traz `value` e `max` None (decisao de Eduardo Kipper em 2026-10-22).
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from sector_fixtures import (
    SECTOR_ADMIN,
    SectorContext,
    build_sector_context,
    sector_principal,
)

from org_api.application.errors import PermissionDeniedError
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.sector_service import PresenceRankingMetric
from org_api.domain.permissions import SECTORS_CREATE
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.sector import SectorType

NOW = datetime(2026, 10, 22, tzinfo=UTC)


@pytest.fixture
def ctx() -> SectorContext:
    return build_sector_context()


def _sector(ctx: SectorContext, name: str) -> str:
    return ctx.service.create(SECTOR_ADMIN, name, SectorType.OPERATIONAL).sector.sector_id


def _property(ctx: SectorContext, property_id: str, property_type: PropertyType) -> None:
    ctx.properties.save(
        Property(
            property_id=property_id,
            code=f"PRO-{property_id}",
            data=PropertyData(
                name=f"Propriedade {property_id}",
                document=f"1111111100{len(ctx.properties.list_by_type(property_type)):04d}",
                type=property_type,
                status=PropertyStatus.ACTIVE,
                state_code="PR",
                city="Curitiba",
                zip_code="80000100",
                address_line="Rua A, 1",
            ),
            created_at=NOW,
            updated_at=NOW,
        ), NO_HISTORY
    )


def _inactivate(ctx: SectorContext, sector_id: str) -> None:
    current = ctx.repository.get_by_id(sector_id)
    assert current is not None
    ctx.service.inactivate(SECTOR_ADMIN, sector_id, expected_version=current.version)


def test_ListPreencheCollaboratorsCountComUmaContagemPorPagina(ctx: SectorContext) -> None:
    reception = _sector(ctx, "Recepção")
    kitchen = _sector(ctx, "Cozinha")
    ctx.collaborators.counts = {reception: 12, kitchen: 3}

    result = ctx.service.list(SECTOR_ADMIN, page=1, page_size=20)

    assert {view.sector.sector_id: view.collaborators_count for view in result.items} == {
        reception: 12,
        kitchen: 3,
    }
    assert ctx.collaborators.calls == [[kitchen, reception]]


def test_ListComServicoDeUsuariosForaDoArDevolveCollaboratorsCountNone(
    ctx: SectorContext,
) -> None:
    _sector(ctx, "Recepção")
    ctx.collaborators.available = False

    result = ctx.service.list(SECTOR_ADMIN, page=1, page_size=20)

    assert [view.collaborators_count for view in result.items] == [None]


def test_ListVaziaNaoConsultaOServicoDeUsuarios(ctx: SectorContext) -> None:
    ctx.service.list(SECTOR_ADMIN, page=1, page_size=20)

    assert ctx.collaborators.calls == []


def test_GetEUpdatePreenchemCollaboratorsCount(ctx: SectorContext) -> None:
    reception = _sector(ctx, "Recepção")
    ctx.collaborators.counts = {reception: 7}

    assert ctx.service.get(SECTOR_ADMIN, reception).collaborators_count == 7
    updated = ctx.service.update(
        SECTOR_ADMIN, reception, "Recepção", SectorType.SUPPORT, expected_version=1
    )
    assert updated.collaborators_count == 7


def test_GetComServicoDeUsuariosForaDoArDevolveCollaboratorsCountNone(
    ctx: SectorContext,
) -> None:
    reception = _sector(ctx, "Recepção")
    ctx.collaborators.available = False

    view = ctx.service.get(SECTOR_ADMIN, reception)

    assert view.collaborators_count is None
    assert view.sector.sector_id == reception


def test_RelatorioTrazAContagemNaColunaColaboradores(ctx: SectorContext) -> None:
    reception = _sector(ctx, "Recepção")
    kitchen = _sector(ctx, "Cozinha")
    ctx.collaborators.counts = {reception: 12, kitchen: 0}

    content = ctx.service.export_report(SECTOR_ADMIN).decode("utf-8-sig").split("\r\n")

    assert content[1:3] == ["Cozinha;Operacional;;0;0;Ativo", "Recepção;Operacional;;0;12;Ativo"]
    assert ctx.collaborators.calls == [[kitchen, reception]]


def test_RelatorioComServicoDeUsuariosForaDoArDeixaAColunaVazia(ctx: SectorContext) -> None:
    _sector(ctx, "Recepção")
    ctx.collaborators.available = False

    content = ctx.service.export_report(SECTOR_ADMIN).decode("utf-8-sig").split("\r\n")

    assert content[1] == "Recepção;Operacional;;0;;Ativo"


def test_RankingSemMetricaOrdenaPorPropriedadesSoComSetoresAtivos(ctx: SectorContext) -> None:
    reception = _sector(ctx, "Recepção")
    kitchen = _sector(ctx, "Cozinha")
    finance = _sector(ctx, "Financeiro")
    old = _sector(ctx, "Antigo")
    _inactivate(ctx, old)
    _property(ctx, "hotel-1", PropertyType.HOTEL)
    _property(ctx, "hotel-2", PropertyType.HOTEL)
    _property(ctx, "sede-1", PropertyType.HEADQUARTERS)
    ctx.type_sectors.replace(PropertyType.HOTEL, (kitchen, reception), 1, NO_HISTORY)
    ctx.type_sectors.replace(PropertyType.HEADQUARTERS, (reception, finance), 1, NO_HISTORY)
    ctx.collaborators.calls.clear()

    result = ctx.service.presence_ranking(SECTOR_ADMIN)

    assert result.metric is PresenceRankingMetric.PROPERTIES
    assert [(item.sector.sector_id, item.value) for item in result.items] == [
        (reception, 3),
        (kitchen, 2),
        (finance, 1),
    ]
    assert result.max == 3
    assert ctx.collaborators.calls == []


def test_RankingDesempataPeloNomeDoSetor(ctx: SectorContext) -> None:
    reception = _sector(ctx, "Recepção")
    kitchen = _sector(ctx, "Cozinha")
    events = _sector(ctx, "Eventos")
    ctx.collaborators.counts = {reception: 5, kitchen: 5, events: 9}

    result = ctx.service.presence_ranking(SECTOR_ADMIN, PresenceRankingMetric.COLLABORATORS)

    assert [item.sector.name for item in result.items] == ["Eventos", "Cozinha", "Recepção"]


def test_RankingDeColaboradoresOrdenaPelaContagemDoServicoDeUsuarios(ctx: SectorContext) -> None:
    reception = _sector(ctx, "Recepção")
    kitchen = _sector(ctx, "Cozinha")
    old = _sector(ctx, "Antigo")
    _inactivate(ctx, old)
    ctx.collaborators.counts = {reception: 4, kitchen: 30, old: 99}
    ctx.collaborators.calls.clear()

    result = ctx.service.presence_ranking(SECTOR_ADMIN, PresenceRankingMetric.COLLABORATORS)

    assert result.metric is PresenceRankingMetric.COLLABORATORS
    assert [(item.sector.sector_id, item.value) for item in result.items] == [
        (kitchen, 30),
        (reception, 4),
    ]
    assert result.max == 30
    # So os setores ativos sao consultados.
    assert ctx.collaborators.calls == [[kitchen, reception]]


def test_RankingLimitCortaALista(ctx: SectorContext) -> None:
    reception = _sector(ctx, "Recepção")
    kitchen = _sector(ctx, "Cozinha")
    events = _sector(ctx, "Eventos")
    ctx.collaborators.counts = {reception: 1, kitchen: 2, events: 3}

    result = ctx.service.presence_ranking(
        SECTOR_ADMIN, PresenceRankingMetric.COLLABORATORS, limit=2
    )

    assert [item.sector.sector_id for item in result.items] == [events, kitchen]
    assert result.max == 3


def test_RankingDeColaboradoresComServicoDeUsuariosForaDoArTrazValoresNone(
    ctx: SectorContext,
) -> None:
    _sector(ctx, "Recepção")
    _sector(ctx, "Cozinha")
    _sector(ctx, "Eventos")
    ctx.collaborators.available = False

    result = ctx.service.presence_ranking(
        SECTOR_ADMIN, PresenceRankingMetric.COLLABORATORS, limit=2
    )

    assert [(item.sector.name, item.value) for item in result.items] == [
        ("Cozinha", None),
        ("Eventos", None),
    ]
    assert result.max is None


def test_RankingDePropriedadesNaoDependeDoServicoDeUsuarios(ctx: SectorContext) -> None:
    _sector(ctx, "Recepção")
    ctx.collaborators.available = False

    result = ctx.service.presence_ranking(SECTOR_ADMIN)

    assert [item.value for item in result.items] == [0]
    assert result.max == 0


def test_RankingSemSetoresAtivosTemMaxZeroESemConsulta(ctx: SectorContext) -> None:
    result = ctx.service.presence_ranking(SECTOR_ADMIN, PresenceRankingMetric.COLLABORATORS)

    assert result.items == ()
    assert result.max == 0
    assert ctx.collaborators.calls == []


def test_RankingExigeLeituraDeSetores(ctx: SectorContext) -> None:
    with pytest.raises(PermissionDeniedError):
        ctx.service.presence_ranking(sector_principal(SECTORS_CREATE))
