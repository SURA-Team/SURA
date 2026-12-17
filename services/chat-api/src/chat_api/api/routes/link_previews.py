"""Rotas da previa de link: `createLinkPreview` e `getLinkPreviewImage` (SPEC-032, T060).

`createLinkPreview` sempre responde 200, com `ready` ou `unavailable`, sem o motivo (N5).
`getLinkPreviewImage` devolve o JPEG recodificado com `Cache-Control: private,
max-age=600` e `X-Content-Type-Options: nosniff`, ou 404 `LINK_PREVIEW_NOT_FOUND`, a
mesma resposta em todos os casos sem imagem (ADR-019). O `linkPreviewId` fora do formato
UUID tambem e 404: o contrato nao tem 400 nessa operacao.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Request, Response, status
from fastapi.responses import JSONResponse
from sura_common.responses import SuccessResponse, build_success_response

from chat_api.api.dependencies import get_correlation_id, get_principal
from chat_api.api.errors import error_response
from chat_api.api.link_preview_dependencies import get_link_preview_service
from chat_api.api.schemas.link_previews import (
    IMAGE_HEADERS,
    IMAGE_MEDIA_TYPE,
    LinkPreviewInput,
    present_link_preview_result,
)
from chat_api.api.validation import NoQuery, validate_query
from chat_api.application.link_preview_service import (
    LinkPreviewNotFoundError,
    LinkPreviewService,
)
from chat_api.domain.permissions import Principal

router = APIRouter(prefix="/api/v1/chat", tags=["Mensagens"])

LINK_PREVIEW_NOT_FOUND_CODE = "LINK_PREVIEW_NOT_FOUND"
LINK_PREVIEW_NOT_FOUND_MESSAGE = "Imagem indisponível."

PrincipalDep = Annotated[Principal, Depends(get_principal)]
ServiceDep = Annotated[LinkPreviewService, Depends(get_link_preview_service)]
CorrelationIdDep = Annotated[str, Depends(get_correlation_id)]
# Sem limite de tamanho no caminho: qualquer valor que nao e uma previa visivel e 404.
LinkPreviewIdPath = Annotated[str, Path(alias="linkPreviewId")]


@router.post("/link-previews", operation_id="createLinkPreview")
def create_link_preview(
    request: Request,
    body: Annotated[LinkPreviewInput, Body()],
    principal: PrincipalDep,
    service: ServiceDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Busca a pagina e guarda a previa; `unavailable` em qualquer falha, sem o motivo."""

    validate_query(NoQuery, request)
    result = service.create_link_preview(principal, body.url, correlation_id=correlation_id)
    return build_success_response(present_link_preview_result(result))


@router.get("/link-previews/{linkPreviewId}/image", operation_id="getLinkPreviewImage")
def get_link_preview_image(
    link_preview_id: LinkPreviewIdPath,
    principal: PrincipalDep,
    service: ServiceDep,
    correlation_id: CorrelationIdDep,
) -> Response:
    """Imagem recodificada da previa, so para quem ve a previa."""

    try:
        image = service.get_link_preview_image(
            principal, link_preview_id, correlation_id=correlation_id
        )
    except LinkPreviewNotFoundError:
        return link_preview_not_found()
    return Response(content=image, media_type=IMAGE_MEDIA_TYPE, headers=dict(IMAGE_HEADERS))


def link_preview_not_found() -> JSONResponse:
    return error_response(
        status.HTTP_404_NOT_FOUND,
        LINK_PREVIEW_NOT_FOUND_CODE,
        LINK_PREVIEW_NOT_FOUND_MESSAGE,
    )
