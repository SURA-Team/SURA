"""Rotas HTTP de arquivos, sob o prefixo /api/v1 do ADR-012."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Path, Request, Response, status
from sura_common.responses import SuccessResponse, build_success_response

from files_api.api.dependencies import (
    get_file_link_service,
    get_file_query_service,
    get_file_read_url_service,
    get_file_search_service,
    get_file_service,
    get_principal,
)
from files_api.api.internal_auth import require_internal_consumer
from files_api.api.presenters import (
    present_file,
    present_file_page,
    present_file_upload,
    present_read_url,
)
from files_api.api.schemas.file import CreateFileInput, FileSearchQuery
from files_api.application.file_link_service import FileLinkService
from files_api.application.file_query_service import FileQueryService
from files_api.application.file_read_url_service import FileReadUrlService
from files_api.application.file_search_service import FileSearchService
from files_api.application.file_service import FileService
from files_api.domain.permissions import Principal

router = APIRouter(prefix="/api/v1/files", tags=["Arquivos"])

ServiceDep = Annotated[FileService, Depends(get_file_service)]
QueryServiceDep = Annotated[FileQueryService, Depends(get_file_query_service)]
ReadUrlServiceDep = Annotated[FileReadUrlService, Depends(get_file_read_url_service)]
SearchServiceDep = Annotated[FileSearchService, Depends(get_file_search_service)]
LinkServiceDep = Annotated[FileLinkService, Depends(get_file_link_service)]
PrincipalDep = Annotated[Principal, Depends(get_principal)]

# O identificador cabe na coluna do registro; o formato e opaco para o consumidor.
FileIdPath = Annotated[str, Path(alias="fileId", min_length=1, max_length=64)]
# Tipo e identificador do recurso que usa o arquivo, informados pelo consumidor. O tipo
# e uma lista fechada do contrato: um tipo novo entra por mudanca no contrato.
ResourceTypePath = Annotated[Literal["property", "userProfile"], Path(alias="resourceType")]
ResourceIdPath = Annotated[
    str,
    Path(alias="resourceId", min_length=1, max_length=128, pattern=r"^[A-Za-z0-9._:-]+$"),
]


@router.get("", operation_id="searchFiles")
def search_files(
    request: Request,
    service: SearchServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    # Os parametros sao validados pelo modelo inteiro, para que um desconhecido seja
    # recusado com HTTP 400 (ADR-011), e so depois da autenticacao.
    query = FileSearchQuery.model_validate(dict(request.query_params))

    return build_success_response(present_file_page(service.search(principal, query.to_criteria())))


@router.post("", operation_id="createFile", status_code=status.HTTP_201_CREATED)
def create_file(
    body: CreateFileInput,
    service: ServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    view = service.create(principal, body.to_domain())

    return build_success_response(present_file_upload(view))


@router.get("/{fileId}", operation_id="getFile")
def get_file(
    file_id: FileIdPath,
    service: QueryServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    return build_success_response(present_file(service.get(principal, file_id)))


@router.get("/{fileId}/preview-url", operation_id="getFilePreviewUrl")
def get_file_preview_url(
    file_id: FileIdPath,
    service: ReadUrlServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    return build_success_response(present_read_url(service.issue_preview(principal, file_id)))


# Operacoes de consumo interno (tag `Interno` do contrato de Arquivos). O servico
# chamador e autenticado pelo token de servico e conferido contra `x-sura-consumidor`
# (ADR-031). Nenhuma permissao de usuario e exigida: o consumidor autoriza o proprio
# recurso antes de chamar.


@router.get(
    "/{fileId}/read-url",
    operation_id="issueFileReadUrl",
    dependencies=[Depends(require_internal_consumer("issueFileReadUrl"))],
    tags=["Interno"],
)
def issue_file_read_url(
    file_id: FileIdPath,
    service: ReadUrlServiceDep,
) -> SuccessResponse:
    return build_success_response(present_read_url(service.issue(file_id)))


@router.put(
    "/{fileId}/links/{resourceType}/{resourceId}",
    operation_id="linkFile",
    dependencies=[Depends(require_internal_consumer("linkFile"))],
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Interno"],
)
def link_file(
    file_id: FileIdPath,
    resource_type: ResourceTypePath,
    resource_id: ResourceIdPath,
    service: LinkServiceDep,
) -> Response:
    service.link(file_id, resource_type, resource_id)

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete(
    "/{fileId}/links/{resourceType}/{resourceId}",
    operation_id="unlinkFile",
    dependencies=[Depends(require_internal_consumer("unlinkFile"))],
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Interno"],
)
def unlink_file(
    file_id: FileIdPath,
    resource_type: ResourceTypePath,
    resource_id: ResourceIdPath,
    service: LinkServiceDep,
) -> Response:
    service.unlink(file_id, resource_type, resource_id)

    return Response(status_code=status.HTTP_204_NO_CONTENT)
