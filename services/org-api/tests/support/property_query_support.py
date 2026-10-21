"""Consulta de listagem de propriedades com padroes, para os testes (TASK-ORG-011)."""

from __future__ import annotations

from typing import Any

from org_api.application.ports.listing import ListSortBy
from org_api.application.ports.property_repository import PropertyQuery


def property_query(**overrides: Any) -> PropertyQuery:
    """Consulta sem filtros, ordenada por nome, na primeira fatia de 10 itens."""

    values: dict[str, Any] = {
        "status": None,
        "search_text": None,
        "document_digits": None,
        "property_type": None,
        "state_codes": None,
        "sort_by": ListSortBy.NAME,
        "descending": False,
        "offset": 0,
        "limit": 10,
    }
    values.update(overrides)

    return PropertyQuery(**values)
