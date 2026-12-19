"""Rotas das pastas (`/api/v1/folders`, tag `Pastas` do contrato de Arquivos; SPEC-002).

O log tecnico das rotas leva a operacao, os identificadores e a correlacao, e nunca o
nome de pessoa nem o motivo da concessao ou da emergencia: esses vao so para a
auditoria (plano da SPEC-002, "Logs").
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request, Response, status
from sura_common.responses import SuccessResponse, build_success_response

from files_api.api.dependencies import (
    get_access_grant_service,
    get_correlation_id,
    get_emergency_access_service,
    get_folder_grant_options_service,
    get_folder_service,
    get_principal,
)
from files_api.api.folder_presenters import (
    present_emergency,
    present_file_access,
    present_folder,
    present_folder_access,
    present_folder_list,
    present_grant,
    present_grant_options,
)
from files_api.api.schemas.file import NoQueryParams
from files_api.api.schemas.folder import (
    CreateAccessGrantInput,
    CreateEmergencyAccessInput,
    CreateFolderInput,
    FileAccessModeInput,
    FolderListQuery,
    RenameFolderInput,
)
from files_api.application.access_grant_service import AccessGrantService
from files_api.application.emergency_access_service import EmergencyAccessService
from files_api.application.folder_grant_options_service import FolderGrantOptionsService
from files_api.application.folder_service import FolderService
from files_api.domain.permissions import Principal
from files_api.infrastructure.folder_operation_log import log_folder_operation

router = APIRouter(prefix="/api/v1/folders", tags=["Pastas"])

FolderServiceDep = Annotated[FolderService, Depends(get_folder_service)]
GrantServiceDep = Annotated[AccessGrantService, Depends(get_access_grant_service)]
OptionsServiceDep = Annotated[FolderGrantOptionsService, Depends(get_folder_grant_options_service)]
EmergencyServiceDep = Annotated[EmergencyAccessService, Depends(get_emergency_access_service)]
PrincipalDep = Annotated[Principal, Depends(get_principal)]
CorrelationDep = Annotated[str, Depends(get_correlation_id)]

_ID = {"min_length": 1, "max_length": 64}
FolderIdPath = Annotated[str, Path(alias="folderId", **_ID)]
FileIdPath = Annotated[str, Path(alias="fileId", **_ID)]
GrantIdPath = Annotated[str, Path(alias="grantId", **_ID)]
EmergencyIdPath = Annotated[str, Path(alias="emergencyAccessId", **_ID)]


@router.get("", operation_id="listFolders")
def list_folders(
    request: Request,
    service: FolderServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    query = FolderListQuery.model_validate(dict(request.query_params))
    result = service.list(
        principal, query.parentId, query.search, query.page, query.pageSize, correlation_id
    )
    log_folder_operation("listFolders", correlation_id, folder_id=query.parentId)
    return build_success_response(present_folder_list(result))


@router.post("", operation_id="createFolder", status_code=status.HTTP_201_CREATED)
def create_folder(
    body: CreateFolderInput,
    service: FolderServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    view = service.create(principal, body.name, body.parentId, correlation_id)
    log_folder_operation("createFolder", correlation_id, folder_id=view.folder.folder_id)
    return build_success_response(present_folder(view))


@router.get("/{folderId}", operation_id="getFolder")
def get_folder(
    folder_id: FolderIdPath,
    request: Request,
    service: FolderServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    NoQueryParams.model_validate(dict(request.query_params))
    view = service.get(principal, folder_id, correlation_id)
    return build_success_response(present_folder(view))


@router.patch("/{folderId}", operation_id="renameFolder")
def rename_folder(
    folder_id: FolderIdPath,
    body: RenameFolderInput,
    service: FolderServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    view = service.rename(principal, folder_id, body.name, correlation_id)
    log_folder_operation("renameFolder", correlation_id, folder_id=folder_id)
    return build_success_response(present_folder(view))


@router.delete(
    "/{folderId}", operation_id="deleteFolder", status_code=status.HTTP_204_NO_CONTENT
)
def delete_folder(
    folder_id: FolderIdPath,
    service: FolderServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> Response:
    service.delete(principal, folder_id, correlation_id)
    log_folder_operation("deleteFolder", correlation_id, folder_id=folder_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{folderId}/grants", operation_id="getFolderAccess")
def get_folder_access(
    folder_id: FolderIdPath,
    service: GrantServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    view = service.get_folder_access(principal, folder_id, correlation_id)
    return build_success_response(present_folder_access(view))


@router.post(
    "/{folderId}/grants", operation_id="createFolderGrant", status_code=status.HTTP_201_CREATED
)
def create_folder_grant(
    folder_id: FolderIdPath,
    body: CreateAccessGrantInput,
    service: GrantServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    view = service.create_folder_grant(principal, folder_id, body.to_input(), correlation_id)
    log_folder_operation(
        "createFolderGrant", correlation_id, folder_id=folder_id, grant_id=view.grant.grant_id
    )
    return build_success_response(present_grant(view))


@router.get("/{folderId}/grant-options", operation_id="getFolderGrantOptions")
def get_folder_grant_options(
    folder_id: FolderIdPath,
    service: OptionsServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    return build_success_response(
        present_grant_options(service.options(principal, folder_id, correlation_id))
    )


@router.delete(
    "/{folderId}/grants/{grantId}",
    operation_id="deleteFolderGrant",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_folder_grant(
    folder_id: FolderIdPath,
    grant_id: GrantIdPath,
    service: GrantServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> Response:
    service.delete_folder_grant(principal, folder_id, grant_id, correlation_id)
    log_folder_operation("deleteFolderGrant", correlation_id, folder_id=folder_id, grant_id=grant_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{folderId}/emergency-accesses",
    operation_id="openFolderEmergencyAccess",
    status_code=status.HTTP_201_CREATED,
)
def open_folder_emergency_access(
    folder_id: FolderIdPath,
    body: CreateEmergencyAccessInput,
    service: EmergencyServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    view = service.open(principal, folder_id, body.reason, correlation_id)
    log_folder_operation("openFolderEmergencyAccess", correlation_id, folder_id=folder_id)
    return build_success_response(present_emergency(view))


@router.get(
    "/{folderId}/emergency-accesses/{emergencyAccessId}",
    operation_id="getFolderEmergencyAccess",
)
def get_folder_emergency_access(
    folder_id: FolderIdPath,
    emergency_id: EmergencyIdPath,
    service: EmergencyServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    view = service.get(principal, folder_id, emergency_id, correlation_id)
    return build_success_response(present_emergency(view))


@router.get("/{folderId}/files/{fileId}/access", operation_id="getFileAccess")
def get_file_access(
    folder_id: FolderIdPath,
    file_id: FileIdPath,
    service: GrantServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    view = service.get_file_access(principal, folder_id, file_id, correlation_id)
    return build_success_response(present_file_access(view))


@router.put("/{folderId}/files/{fileId}/access", operation_id="setFileAccessMode")
def set_file_access_mode(
    folder_id: FolderIdPath,
    file_id: FileIdPath,
    body: FileAccessModeInput,
    service: GrantServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    view = service.set_file_access_mode(principal, folder_id, file_id, body.mode, correlation_id)
    log_folder_operation("setFileAccessMode", correlation_id, folder_id=folder_id, file_id=file_id)
    return build_success_response(present_file_access(view))


@router.post(
    "/{folderId}/files/{fileId}/access/grants",
    operation_id="createFileGrant",
    status_code=status.HTTP_201_CREATED,
)
def create_file_grant(
    folder_id: FolderIdPath,
    file_id: FileIdPath,
    body: CreateAccessGrantInput,
    service: GrantServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    view = service.create_file_grant(
        principal, folder_id, file_id, body.to_input(), correlation_id
    )
    log_folder_operation(
        "createFileGrant",
        correlation_id,
        folder_id=folder_id,
        file_id=file_id,
        grant_id=view.grant.grant_id,
    )
    return build_success_response(present_grant(view))


@router.delete(
    "/{folderId}/files/{fileId}/access/grants/{grantId}",
    operation_id="deleteFileGrant",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_file_grant(
    folder_id: FolderIdPath,
    file_id: FileIdPath,
    grant_id: GrantIdPath,
    service: GrantServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> Response:
    service.delete_file_grant(principal, folder_id, file_id, grant_id, correlation_id)
    log_folder_operation(
        "deleteFileGrant", correlation_id, folder_id=folder_id, file_id=file_id, grant_id=grant_id
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
