"""Conversao dos setores para o formato `Sector` do contrato."""

from __future__ import annotations

from typing import Any

from org_api.application.pagination import PagedResult
from org_api.application.sector_property_management_service import SectorUnit
from org_api.application.sector_service import (
    PresenceRankingResult,
    SectorListResult,
    SectorView,
)
from org_api.domain.sector import SectorType

# Rotulos dos tipos de setor no formulario, como no exemplo de `getSectorFormOptions`.
SECTOR_TYPE_LABELS = {
    SectorType.OPERATIONAL: "Operacional",
    SectorType.ADMINISTRATIVE: "Administrativo",
    SectorType.SUPPORT: "Suporte",
}


def present_sector(view: SectorView) -> dict[str, Any]:
    """Monta o objeto `Sector`.

    `collaboratorsCount` e null quando o Servico de Usuarios nao responde (TASK-ORG-026).
    `jobTitles` nao faz parte de `Sector` (TASK-ORG-021): os cargos do setor
    sao consultados em `getSectorJobTitles`.
    """

    sector = view.sector
    body: dict[str, Any] = {
        "id": sector.sector_id,
        "code": sector.code,
        "name": sector.name,
        "type": sector.type.value,
        "presence": [item.value for item in sector.presence],
        "propertiesCount": view.properties_count,
        "collaboratorsCount": view.collaborators_count,
        "status": sector.status.value,
    }

    return body


def present_presence_ranking(result: PresenceRankingResult) -> dict[str, Any]:
    """Monta `data` de `getSectorPresenceRanking`; `value` e `max` null sem a contagem."""

    return {
        "metric": result.metric.value,
        "items": [
            {
                "id": item.sector.sector_id,
                "name": item.sector.name,
                "presence": [presence.value for presence in item.sector.presence],
                "value": item.value,
            }
            for item in result.items
        ],
        "max": result.max,
    }


def present_sector_units(result: PagedResult[SectorUnit]) -> dict[str, Any]:
    """Monta `data` de `listSectorPropertyManagement`."""

    return {
        "items": [_present_sector_unit(unit) for unit in result.items],
        "pagination": {
            "page": result.page,
            "pageSize": result.page_size,
            "totalItems": result.total_items,
            "totalPages": result.total_pages,
        },
    }


def _present_sector_unit(unit: SectorUnit) -> dict[str, Any]:
    prop = unit.property
    body: dict[str, Any] = {
        "property": {
            "id": prop.property_id,
            "name": prop.data.name,
            "status": prop.data.status.value,
            "region": prop.region,
        },
    }
    if unit.team_in_reach:
        body["teamCount"] = unit.team_count
    if unit.manager_id is not None:
        manager = {"id": unit.manager_id}
        if unit.manager_name:
            manager["name"] = unit.manager_name
        body["primaryManager"] = manager

    return body


def present_sector_list(result: SectorListResult) -> dict[str, Any]:
    """Monta `data` da listagem, com `items` e `pagination`."""

    return {
        "items": [present_sector(view) for view in result.items],
        "pagination": {
            "page": result.page,
            "pageSize": result.page_size,
            "totalItems": result.total_items,
            "totalPages": result.total_pages,
        },
    }


def present_sector_form_options(types: tuple[SectorType, ...]) -> dict[str, Any]:
    """Monta `data` de `getSectorFormOptions`: so os tipos, sem cargos (ADR-020)."""

    return {
        "types": [
            {"label": SECTOR_TYPE_LABELS[sector_type], "value": sector_type.value}
            for sector_type in types
        ]
    }
