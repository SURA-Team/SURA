"""Conversao das propriedades para o formato `Property` do contrato."""

from __future__ import annotations

from typing import Any

from org_api.application.property_service import (
    LinkedUserListResult,
    LinkedUserView,
    PropertyListResult,
    PropertyView,
)


def present_property(view: PropertyView) -> dict[str, Any]:
    """Monta o objeto `Property` do contrato, omitindo campos opcionais sem valor."""

    prop = view.property
    data = prop.data
    body: dict[str, Any] = {
        "id": prop.property_id,
        "code": prop.code,
        "name": data.name,
        "document": data.document,
        "status": data.status.value,
        "type": data.type.value,
        "region": prop.region,
        "city": data.city,
        "state": prop.state_name,
        "stateCode": data.state_code,
        "zipCode": data.zip_code,
        "addressLine": data.address_line,
    }
    optional = {
        "managerId": data.manager_id,
        "managerName": view.manager_name,
        "phone": data.phone,
        "email": data.email,
        "notes": data.notes,
        "photoFileId": data.photo_file_id,
        "photoUrl": view.photo_url,
        "photoDescription": data.photo_description,
        "collaboratorsCount": view.collaborators_count,
        "jobTitlesCount": view.job_titles_count,
    }
    body.update({key: value for key, value in optional.items() if value is not None})
    if view.sectors is not None:
        body["sectors"] = [
            {"id": sector.sector_id, "name": sector.name} for sector in view.sectors
        ]

    return body


def present_property_list(result: PropertyListResult) -> dict[str, Any]:
    """Monta `data` da listagem, com `items` e `pagination`."""

    return {
        "items": [present_property(view) for view in result.items],
        "pagination": {
            "page": result.page,
            "pageSize": result.page_size,
            "totalItems": result.total_items,
            "totalPages": result.total_pages,
        },
    }


def present_linked_user(view: LinkedUserView) -> dict[str, Any]:
    """Monta o `LinkedUser`: `name` e `email` ausentes, e nao nulos, quando nao ha valor."""

    body: dict[str, Any] = {
        "id": view.user_id,
        "sector": {"id": view.sector.sector_id, "name": view.sector.name},
    }
    if view.name is not None:
        body["name"] = view.name
    if view.email is not None:
        body["email"] = view.email

    return body


def present_linked_user_list(result: LinkedUserListResult) -> dict[str, Any]:
    """Monta `data` de `listPropertyLinkedUsers`, com `items` e `pagination`."""

    return {
        "items": [present_linked_user(view) for view in result.items],
        "pagination": {
            "page": result.page,
            "pageSize": result.page_size,
            "totalItems": result.total_items,
            "totalPages": result.total_pages,
        },
    }
