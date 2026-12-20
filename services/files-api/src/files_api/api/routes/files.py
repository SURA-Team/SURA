"""Rotas HTTP de arquivos, sob o prefixo /api/v1 do ADR-012."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    Path,
    Query,
    Request,
    Response,
    status,
)
from sura_common.responses import SuccessResponse, build_success_response

from files_api.api.dependencies import (
    get_correlation_id,
    get_file_link_service,
    get_file_query_service,
    get_file_read_url_service,
    get_file_search_service,
    get_file_service,
    get_file_summary_service,
    get_file_uploader_options,
    get_immediate_verification,
    get_principal,
    get_upload_completion,
    get_upload_policy,
)
from files_api.api.internal_auth import require_internal_consumer
from files_api.api.presenters import (
    present_file,
    present_file_page,
    present_file_summary,
    present_file_upload,
    present_file_view,
    present_read_url,
    present_read_urls,
    present_upload_policy,
    present_uploader_page,
)
from files_api.api.schemas.file import (
    CreateFileInput,
    FileReadUrlsInput,
    FileSearchQuery,
    FileUploadersQuery,
    NoQueryParams,
)
from files_api.application.file_link_service import FileLinkService
from files_api.application.file_query_service import FileQueryService
from files_api.application.file_read_url_service import FileReadUrlService
from files_api.application.file_search_service import FileSearchService
from files_api.application.file_service import FileService
from files_api.application.file_summary_service import FileSummaryService
from files_api.application.file_uploader_options import FileUploaderOptions
from files_api.application.upload_completion import (
    ImmediateVerification,
    UploadCompletion,
)
from files_api.domain.permissions import Principal
from files_api.domain.upload_policy import UploadPolicy

router = APIRouter(prefix="/api/v1/files", tags=["Arquivos"])

ServiceDep = Annotated[FileService, Depends(get_file_service)]
QueryServiceDep = Annotated[FileQueryService, Depends(get_file_query_service)]
ReadUrlServiceDep = Annotated[FileReadUrlService, Depends(get_file_read_url_service)]
SearchServiceDep = Annotated[FileSearchService, Depends(get_file_search_service)]
UploaderOptionsDep = Annotated[FileUploaderOptions, Depends(get_file_uploader_options)]
LinkServiceDep = Annotated[FileLinkService, Depends(get_file_link_service)]
SummaryServiceDep = Annotated[FileSummaryService, Depends(get_file_summary_service)]
PrincipalDep = Annotated[Principal, Depends(get_principal)]
PolicyDep = Annotated[UploadPolicy, Depends(get_upload_policy)]
CompletionDep = Annotated[UploadCompletion, Depends(get_upload_completion)]
VerificationDep = Annotated[ImmediateVerification, Depends(get_immediate_verification)]
CorrelationDep = Annotated[str, Depends(get_correlation_id)]

# O identificador cabe na coluna do registro; o formato e opaco para o consumidor.
FileIdPath = Annotated[str, Path(alias="fileId", min_length=1, max_length=64)]
# Tipo e identificador do recurso que usa o arquivo, informados pelo consumidor. O tipo
# e uma lista fechada do contrato: um tipo novo entra por mudanca no contrato.
# `chatMessage` e o anexo de uma mensagem do Chat (ADR-054, item 6; SPEC-001 para a SPEC-029).
ResourceTypePath = Annotated[
    Literal["property", "userProfile", "chatMessage"], Path(alias="resourceType")
]
ResourceIdPath = Annotated[
    str,
    Path(alias="resourceId", min_length=1, max_length=128, pattern=r"^[A-Za-z0-9._:-]+$"),
]
# Autor da mensagem do Chat: obrigatorio so com `chatMessage`, conferido na aplicacao
# (ADR-054, item 11; SPEC-029, R10). Nos demais tipos e ignorado.
AuthorUserIdQuery = Annotated[str | None, Query(alias="authorUserId", min_length=1, max_length=64)]


@router.get("", operation_id="searchFiles")
def search_files(
    request: Request,
    service: SearchServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    # Os parametros sao validados pelo modelo inteiro, para que um desconhecido seja
    # recusado com HTTP 400 (ADR-011), e so depois da autenticacao.
    query = FileSearchQuery.model_validate(dict(request.query_params))

    return build_success_response(
        present_file_page(service.search(principal, query.to_criteria(), correlation_id))
    )


@router.post("", operation_id="createFile", status_code=status.HTTP_201_CREATED)
def create_file(
    body: CreateFileInput,
    service: ServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    view = service.create(principal, body.to_domain(), correlation_id)

    return build_success_response(present_file_upload(view))


@router.get("/upload-policy", operation_id="getFileUploadPolicy")
def get_file_upload_policy(
    request: Request,
    policy: PolicyDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    # So o access token: a politica nao e dado sensivel (contrato de Arquivos). A
    # operacao nao tem parametros; um desconhecido e recusado (ADR-011).
    del principal
    NoQueryParams.model_validate(dict(request.query_params))

    return build_success_response(present_upload_policy(policy))


@router.get("/uploaders", operation_id="getFileUploaderOptions")
def list_file_uploaders(
    request: Request,
    service: UploaderOptionsDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    # Validados depois da autenticacao, como em `searchFiles`.
    query = FileUploadersQuery.model_validate(dict(request.query_params))
    result = service.find_page(principal, query.page, query.pageSize, correlation_id)

    return build_success_response(present_uploader_page(result))


@router.post("/read-urls", operation_id="getFileReadUrls")
def get_file_read_urls(
    body: FileReadUrlsInput,
    service: ReadUrlServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    # Sem permissao unica: cada arquivo segue a regra da finalidade, e o que a pessoa nao
    # pode receber so nao volta na lista (contrato de Arquivos).
    items = service.issue_batch(principal, body.fileIds, correlation_id)

    return build_success_response(present_read_urls(items))


# As rotas de caminho fixo ficam acima desta: `/{fileId}` tambem casaria com elas.
@router.get("/{fileId}", operation_id="getFile")
def get_file(
    file_id: FileIdPath,
    service: QueryServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    return build_success_response(present_file_view(service.get(principal, file_id, correlation_id)))


@router.get("/{fileId}/preview-url", operation_id="getFilePreviewUrl")
def get_file_preview_url(
    file_id: FileIdPath,
    service: ReadUrlServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    return build_success_response(
        present_read_url(service.issue_preview(principal, file_id, correlation_id))
    )


@router.post("/{fileId}/upload-url", operation_id="renewFileUploadUrl")
def renew_file_upload_url(
    file_id: FileIdPath,
    service: ServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    return build_success_response(present_file_upload(service.renew_upload_url(principal, file_id)))


@router.post(
    "/{fileId}/upload-completion",
    operation_id="completeFileUpload",
    status_code=status.HTTP_202_ACCEPTED,
)
def complete_file_upload(
    file_id: FileIdPath,
    service: CompletionDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
    verification: VerificationDep,
    background_tasks: BackgroundTasks,
) -> SuccessResponse:
    result = service.complete(principal, file_id, correlation_id)
    # A verificacao roda depois da resposta, no mesmo processo (SPEC-001, R1): ler ate
    # 25 MB e converter a imagem nao atrasa a confirmacao.
    # Uma confirmacao repetida enquanto a verificacao ainda roda nao agenda outra.
    if result.verification_needed and verification.reserve(file_id):
        background_tasks.add_task(verification.run, file_id, correlation_id)

    return build_success_response(present_file(result.record))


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
    author_user_id: AuthorUserIdQuery = None,
) -> Response:
    service.link(file_id, resource_type, resource_id, author_user_id)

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


@router.get(
    "/{fileId}/summary",
    operation_id="getFileSummary",
    dependencies=[Depends(require_internal_consumer("getFileSummary"))],
    tags=["Interno"],
)
def get_file_summary(
    file_id: FileIdPath,
    service: SummaryServiceDep,
) -> SuccessResponse:
    return build_success_response(present_file_summary(service.summary(file_id)))
