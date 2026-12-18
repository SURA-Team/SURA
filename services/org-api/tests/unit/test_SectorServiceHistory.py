"""Historico do setor (SPEC-012, T011; cenarios 1.2, 1.3 e 1.9; research D5)."""

from __future__ import annotations

import pytest
from history_support import history_summary
from sector_fixtures import FIXED_NOW, SECTOR_ADMIN, SectorContext

from org_api.application.errors import SectorHasLinkedUsersError
from org_api.application.ports.sector_link_inspector import SectorBlockingLinks
from org_api.domain.history import HistoryActor
from org_api.domain.sector import SectorType


def _created(ctx: SectorContext, name: str = "Recepção") -> str:
    return ctx.service.create(SECTOR_ADMIN, name, SectorType.OPERATIONAL).sector.sector_id


def test_CadastroGravaCreatedComAutorEInstante(sector_ctx: SectorContext) -> None:
    sector_id = _created(sector_ctx)

    (entry,) = sector_ctx.history.entries
    assert history_summary([entry]) == [(sector_id, "created", None, {})]
    assert (entry.actor, entry.occurred_at) == (HistoryActor("user-1", "Nome user-1"), FIXED_NOW)


def test_EdicaoGravaONomeEOTipoMudados(sector_ctx: SectorContext) -> None:
    sector_id = _created(sector_ctx)

    sector_ctx.service.update(
        SECTOR_ADMIN, sector_id, "Portaria", SectorType.SUPPORT, expected_version=1
    )

    assert history_summary(sector_ctx.history.entries[1:]) == [
        (
            sector_id,
            "updated",
            None,
            {"name": ("Recepção", "Portaria"), "type": ("operational", "support")},
        )
    ]


def test_EdicaoSemMudancaNaoGravaItem(sector_ctx: SectorContext) -> None:
    sector_id = _created(sector_ctx)

    sector_ctx.service.update(
        SECTOR_ADMIN, sector_id, "Recepção", SectorType.OPERATIONAL, expected_version=1
    )

    assert len(sector_ctx.history.entries) == 1


def test_InativacaoEReativacaoGravamUmItemSemCampos(sector_ctx: SectorContext) -> None:
    sector_id = _created(sector_ctx)

    sector_ctx.service.inactivate(SECTOR_ADMIN, sector_id, expected_version=1)
    sector_ctx.service.activate(SECTOR_ADMIN, sector_id, expected_version=2)

    assert history_summary(sector_ctx.history.entries[1:]) == [
        (sector_id, "inactivated", None, {}),
        (sector_id, "activated", None, {}),
    ]


def test_InativacaoRecusadaNaoGravaItem(sector_ctx: SectorContext) -> None:
    sector_id = _created(sector_ctx)
    sector_ctx.links.links[sector_id] = SectorBlockingLinks(property_types=("hotel",))

    with pytest.raises(SectorHasLinkedUsersError):
        sector_ctx.service.inactivate(SECTOR_ADMIN, sector_id, expected_version=1)

    assert len(sector_ctx.history.entries) == 1
