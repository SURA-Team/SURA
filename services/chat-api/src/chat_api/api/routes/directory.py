"""Rota `searchChatDirectory` (`GET /api/v1/chat/directory`; DEC-003 q3)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sura_common.responses import SuccessResponse, build_success_response

from chat_api.api.dependencies import (
    get_access_token,
    get_correlation_id,
    get_directory_queries,
    get_principal,
)
from chat_api.api.schemas.conversations import DirectoryQuery, present_profile
from chat_api.api.validation import validate_query
from chat_api.application.directory_queries import DirectoryQueries
from chat_api.domain.permissions import Principal

router = APIRouter(prefix="/api/v1/chat", tags=["Diretório"])


@router.get("/directory", operation_id="searchChatDirectory")
def search_chat_directory(
    request: Request,
    principal: Annotated[Principal, Depends(get_principal)],
    queries: Annotated[DirectoryQueries, Depends(get_directory_queries)],
    access_token: Annotated[str, Depends(get_access_token)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> SuccessResponse:
    """Colegas ativos pelo nome, so com nome, foto, cargo e propriedade."""

    query = validate_query(DirectoryQuery, request)
    page = queries.search(
        principal,
        search=query.search,
        page=query.page,
        page_size=query.pageSize,
        access_token=access_token,
        correlation_id=correlation_id,
        exclude_restricted=query.excludeRestricted,
    )
    return build_success_response(
        {
            "items": [present_profile(item) for item in page.items],
            "pagination": {
                "page": page.page,
                "pageSize": page.page_size,
                "totalItems": page.total_items,
                "totalPages": page.total_pages,
            },
        }
    )
