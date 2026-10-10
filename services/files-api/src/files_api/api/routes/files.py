"""Rotas HTTP de arquivos, sob o prefixo /api/v1 do ADR-012."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sura_common.responses import SuccessResponse, build_success_response

from files_api.api.dependencies import get_file_service, get_principal
from files_api.api.presenters import present_file_upload
from files_api.api.schemas.file import CreateFileInput
from files_api.application.file_service import FileService
from files_api.domain.permissions import Principal

router = APIRouter(prefix="/api/v1/files", tags=["Arquivos"])

ServiceDep = Annotated[FileService, Depends(get_file_service)]
PrincipalDep = Annotated[Principal, Depends(get_principal)]


@router.post("", operation_id="createFile", status_code=status.HTTP_201_CREATED)
def create_file(
    body: CreateFileInput,
    service: ServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    view = service.create(principal, body.to_domain())

    return build_success_response(present_file_upload(view))
