"""Conversao dos setores de um tipo para o formato `PropertyTypeSectors` do contrato."""

from __future__ import annotations

from typing import Any

from org_api.application.property_type_sector_service import PropertyTypeSectorsView


def present_property_type_sectors(view: PropertyTypeSectorsView) -> dict[str, Any]:
    return {
        "type": view.property_type.value,
        "sectors": [
            {"id": sector.sector_id, "name": sector.name} for sector in view.sectors
        ],
    }
