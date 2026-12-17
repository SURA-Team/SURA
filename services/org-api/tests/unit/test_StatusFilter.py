"""Traducao do filtro de situacao das listas para as situacoes do setor (SPEC-006, D1)."""

from __future__ import annotations

import pytest

from org_api.domain.sector import SectorStatus
from org_api.domain.status_filter import StatusFilter, sector_statuses


def test_StatusFilterTemOsValoresDoContrato() -> None:
    assert [item.value for item in StatusFilter] == ["all", "active", "inactive"]


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        # Omitido: so os ativos (`RN-ORG-170`).
        (None, frozenset({SectorStatus.ACTIVE})),
        (StatusFilter.ACTIVE, frozenset({SectorStatus.ACTIVE})),
        (StatusFilter.INACTIVE, frozenset({SectorStatus.INACTIVE})),
        # "Todas": sem filtro de situacao (DEC-012).
        (StatusFilter.ALL, frozenset()),
    ],
)
def test_TraduzOFiltroParaAsSituacoes(
    status: StatusFilter | None, expected: frozenset[SectorStatus]
) -> None:
    assert sector_statuses(status) == expected
