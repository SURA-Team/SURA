"""Consulta de listagem de setores com padroes, para os testes (TASK-ORG-011)."""

from __future__ import annotations

from typing import Any

from org_api.application.ports.listing import ListSortBy
from org_api.application.ports.sector_repository import SectorQuery


def sector_query(**overrides: Any) -> SectorQuery:
    """Consulta sem filtros, ordenada por nome, na primeira fatia de 10 itens."""

    values: dict[str, Any] = {
        "status": None,
        "search_text": None,
        "sector_type": None,
        "sector_ids": None,
        "sort_by": ListSortBy.NAME,
        "descending": False,
        "offset": 0,
        "limit": 10,
    }
    values.update(overrides)

    return SectorQuery(**values)
