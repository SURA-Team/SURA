"""Conversao das propriedades para o formato `Property` do contrato."""

from __future__ import annotations

from typing import Any

from org_api.application.property_service import PropertyListResult, PropertyView


def present_property(view: PropertyView) -> dict[str, Any]:
    """Monta o objeto `Property`, omitindo campos opcionais sem valor.

    `collaboratorsCount` fica de fora quando o Servico de Usuarios nao respondeu.
    `managerName`, `photoUrl`, `sectors` e `history` dependem das TASK-ORG-001,
    TASK-ORG-002 e TASK-ORG-005 e do historico, que tem recorte posterior.
    """

    prop = view.property
    data = prop.data
    body: dict[str, Any] = {
        "id": prop.property_id,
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
        "jobTitlesCount": view.job_titles_count,
    }
    optional = {
        "managerId": data.manager_id,
        "phone": data.phone,
        "email": data.email,
        "notes": data.notes,
        "photoFileId": data.photo_file_id,
        "photoDescription": data.photo_description,
        "collaboratorsCount": view.collaborators_count,
    }
    body.update({key: value for key, value in optional.items() if value is not None})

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
