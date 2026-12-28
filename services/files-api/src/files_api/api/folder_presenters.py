"""Objetos de resposta das operacoes de pasta (contrato de Arquivos, tag `Pastas`).

Campos opcionais sem valor ficam ausentes, e nao nulos, como no resto do contrato.
"""

from __future__ import annotations

from typing import Any

from files_api.api.presenters import format_utc
from files_api.application.access_grant_service import (
    FileAccessView,
    FolderAccessView,
    GrantView,
)
from files_api.application.emergency_access_service import EmergencyAccessView
from files_api.application.folder_grant_options_service import FolderGrantOptions
from files_api.application.folder_service import FolderList, FolderView
from files_api.application.unit_names import OwnerUnitView


def present_owner_unit(owner: OwnerUnitView) -> dict[str, Any]:
    return _without_none(
        {
            "propertyId": owner.property_id,
            "propertyName": owner.property_name,
            "sectorId": owner.sector_id,
            "sectorName": owner.sector_name,
        }
    )


def present_folder(view: FolderView) -> dict[str, Any]:
    folder = view.folder
    viewer: dict[str, Any] = {"canManageAccess": view.can_manage_access}
    if view.emergency is not None:
        viewer["emergencyAccess"] = {
            "id": view.emergency.emergency_id,
            "expiresAt": format_utc(view.emergency.expires_at),
        }
    body: dict[str, Any] = {
        "id": folder.folder_id,
        "name": folder.name,
        "ownerUnit": present_owner_unit(view.owner),
        "createdById": folder.created_by_id,
        "createdAt": format_utc(folder.created_at),
        "updatedAt": format_utc(folder.updated_at),
        "viewerAccess": viewer,
    }
    # So o `admin` recebe pasta sem acesso, e so o nome e a unidade dona (FR-024).
    if view.content_locked:
        body["contentLocked"] = True
    # Na subpasta sem acesso a pasta-mae, o caminho nao e devolvido (`DEC-081` q1).
    if view.shared_without_parent:
        body["sharedWithoutParent"] = True
    elif folder.parent_id is not None:
        body["parentId"] = folder.parent_id
    return body


def present_folder_list(result: FolderList) -> dict[str, Any]:
    page = result.page
    return {
        "items": [present_folder(view) for view in page.items],
        "pagination": {
            "page": page.page,
            "pageSize": page.page_size,
            "totalItems": page.total_items,
            "totalPages": page.total_pages,
        },
        "canCreateFolder": result.can_create_folder,
    }


def present_grant(view: GrantView) -> dict[str, Any]:
    grant = view.grant
    body = _without_none(
        {
            "id": grant.grant_id,
            "type": grant.grant_type.value,
            "roleCode": grant.role_code,
            "roleName": view.role_name,
            "propertyId": grant.property_id,
            "propertyName": view.property_name,
            "sectorId": grant.sector_id,
            "sectorName": view.sector_name,
            "userId": grant.user_id,
            "userName": view.user_name,
            "reason": grant.reason,
            "expiresAt": format_utc(grant.expires_at) if grant.expires_at else None,
            "grantedById": grant.granted_by_id,
            "grantedAt": format_utc(grant.granted_at),
        }
    )
    if grant.is_individual:
        body["expired"] = view.expired
    return body


def present_folder_access(view: FolderAccessView) -> dict[str, Any]:
    return {
        "folderId": view.folder.folder_id,
        "ownerUnit": present_owner_unit(view.owner),
        "canManageAccess": view.can_manage_access,
        "grants": [present_grant(grant) for grant in view.grants],
    }


def present_file_access(view: FileAccessView) -> dict[str, Any]:
    return {
        "fileId": view.record.file_id,
        "folderId": view.folder_id,
        "mode": view.record.access_mode.value,
        "canManageAccess": view.can_manage_access,
        "grants": [present_grant(grant) for grant in view.grants],
    }


def present_grant_options(options: FolderGrantOptions) -> dict[str, Any]:
    return {
        "roles": [{"roleCode": role.code, "roleName": role.name} for role in options.roles],
        "properties": [
            {
                "propertyId": entry.property_id,
                "propertyName": entry.name,
                "type": entry.property_type.value,
                "sectors": [
                    {"sectorId": sector.sector_id, "sectorName": sector.name}
                    for sector in entry.sectors
                ],
            }
            for entry in options.properties
        ],
    }


def present_emergency(view: EmergencyAccessView) -> dict[str, Any]:
    access = view.access
    return _without_none(
        {
            "id": access.emergency_id,
            "folderId": access.folder_id,
            "openedById": access.opened_by_id,
            "openedByName": view.opened_by_name,
            "reason": access.reason,
            "openedAt": format_utc(access.opened_at),
            "expiresAt": format_utc(access.expires_at),
            "active": view.active,
        }
    )


def _without_none(values: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in values.items() if value is not None}
