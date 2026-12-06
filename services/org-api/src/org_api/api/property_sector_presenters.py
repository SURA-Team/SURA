"""Monta `PropertySectorDetail` e `PropertySectorManagers` do contrato (SPEC-009)."""

from __future__ import annotations

from typing import Any

from org_api.api.job_title_presenters import present_job_title
from org_api.application.property_sector_service import (
    PropertySectorDetailView,
    PropertySectorManagersView,
)


def present_property_sector_detail(view: PropertySectorDetailView) -> dict[str, Any]:
    """`collaboratorsCount` e `link.status` saem sempre, nulos sem a contagem."""

    sector = view.sector

    return {
        "propertyId": view.property.property_id,
        "sector": {
            "id": sector.sector_id,
            "code": sector.code,
            "name": sector.name,
            "type": sector.type.value,
        },
        "link": {
            "status": view.link_status,
            "propertyType": view.property.data.type.value,
        },
        "managers": _managers(view.managers),
        "reference": _reference(view.managers),
        "collaboratorsCount": view.collaborators_count,
        "jobTitles": [present_job_title(job_title) for job_title in view.job_titles],
    }


def present_property_sector_managers(view: PropertySectorManagersView) -> dict[str, Any]:
    return {
        "propertyId": view.property_id,
        "sectorId": view.sector_id,
        "managers": _managers(view),
        "reference": _reference(view),
    }


def _managers(view: PropertySectorManagersView) -> list[dict[str, Any]]:
    """Principal primeiro, na ordem gravada; `name` omitido quando nao veio."""

    return [
        {**_person(manager.user_id, view), "primary": manager.primary}
        for manager in view.managers
    ]


def _reference(view: PropertySectorManagersView) -> dict[str, Any]:
    """`reference.manager` e omitido quando nao ha principal a citar (propriedade inativa)."""

    body: dict[str, Any] = {"source": view.reference.source}
    if view.reference.manager_id is not None:
        body["manager"] = _person(view.reference.manager_id, view)

    return body


def _person(user_id: str, view: PropertySectorManagersView) -> dict[str, Any]:
    body: dict[str, Any] = {"id": user_id}
    name = view.names.get(user_id)
    if name:
        body["name"] = name

    return body
