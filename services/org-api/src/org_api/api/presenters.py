"""Conversao das propriedades para o formato `Property` do contrato."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from org_api.api.history_presenters import present_history_entries
from org_api.application.ports.sector_catalog import SectorRef
from org_api.application.property_service import (
    LinkedUserListResult,
    LinkedUserView,
    PropertyListResult,
    PropertyView,
)
from org_api.domain.history import HistoryEntry
from org_api.domain.property_managers import PropertyManagerAssignment


def present_property(
    view: PropertyView, history: Sequence[HistoryEntry] | None = None
) -> dict[str, Any]:
    """Monta o objeto `Property` do contrato, omitindo campos opcionais sem valor.

    `managers` traz os responsaveis, com o principal primeiro; `managerId` e `managerName`
    continuam, obsoletos, com o principal (SPEC-013, research D1). A propriedade inativa
    nao tem nenhum dos tres. `history` so existe em `getProperty` e para quem pode consultar
    o historico (SPEC-012, D10); vazio, a propriedade ainda nao tem itens.
    """

    prop = view.property
    data = prop.data
    primary_id = data.primary_manager_id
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
        "managerId": primary_id,
        "managerName": view.manager_names.get(primary_id) if primary_id else None,
        "phone": data.phone,
        "email": data.email,
        "notes": data.notes,
        "photoFileId": data.photo_file_id,
        "photoUrl": view.photo_url,
        "photoDescription": data.photo_description,
        "jobTitlesCount": view.job_titles_count,
    }
    body.update({key: value for key, value in optional.items() if value is not None})
    # Nulo quando o Servico de Usuarios nao responde, e nunca 0 (SPEC-011, FR-010).
    body["collaboratorsCount"] = view.collaborators_count
    if view.collaborator_previews:
        body["collaboratorPreviews"] = [
            {"id": person.user_id, "name": person.name}
            for person in view.collaborator_previews
        ]
    if data.managers:
        body["managers"] = [_present_manager(view, manager) for manager in data.managers]
    if view.sectors is not None:
        body["sectors"] = [_present_sector(view, sector) for sector in view.sectors]
    if history is not None:
        body["history"] = present_history_entries(history)

    return body


def _present_sector(view: PropertyView, sector: SectorRef) -> dict[str, Any]:
    """`PropertySectorRef`: `linkStatus` so em `getProperty` e com a contagem (SPEC-009)."""

    item: dict[str, Any] = {"id": sector.sector_id, "name": sector.name}
    status = view.sector_link_status.get(sector.sector_id)
    if status is not None:
        item["linkStatus"] = status

    return item


def _present_manager(view: PropertyView, manager: PropertyManagerAssignment) -> dict[str, Any]:
    """`PropertyManager`: `name` ausente, e nao nulo, quando nao foi obtido (research D4)."""

    item: dict[str, Any] = {"id": manager.user_id}
    name = view.manager_names.get(manager.user_id)
    if name:
        item["name"] = name
    item["primary"] = manager.primary
    # Cargo e propriedade do vinculo oficial, so quando resolvidos (SPEC-013, research D10).
    link = view.manager_links.get(manager.user_id)
    if link is not None and link.job_title_name:
        item["jobTitleName"] = link.job_title_name
    if link is not None and link.link_property_name:
        item["linkPropertyName"] = link.link_property_name

    return item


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
    if view.job_title is not None:
        body["jobTitle"] = {"id": view.job_title.job_title_id, "name": view.job_title.name}

    return body


def present_linked_user_list(result: LinkedUserListResult) -> dict[str, Any]:
    """Monta `data` de `listPropertyLinkedUsers`, com `items` e `pagination`."""

    body: dict[str, Any] = {
        "items": [present_linked_user(view) for view in result.items],
        "pagination": {
            "page": result.page,
            "pageSize": result.page_size,
            "totalItems": result.total_items,
            "totalPages": result.total_pages,
        },
    }
    # Convites pendentes: so quando a contagem foi pedida e lida (SPEC-018, D5).
    if result.pending_invitations_count is not None:
        body["pendingInvitationsCount"] = result.pending_invitations_count

    return body
