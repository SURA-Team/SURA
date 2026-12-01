"""Rotas das conversas: `listConversations` e `getConversation` (contrato de Chat)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request
from sura_common.responses import SuccessResponse, build_success_response

from chat_api.api.dependencies import (
    get_access_token,
    get_conversation_queries,
    get_correlation_id,
    get_principal,
)
from chat_api.api.schemas.conversations import (
    ConversationListQuery,
    present_conversation,
)
from chat_api.api.validation import NoQuery, validate_query
from chat_api.application.conversation_queries import ConversationQueries
from chat_api.domain.permissions import Principal

router = APIRouter(prefix="/api/v1/chat", tags=["Conversas"])

PrincipalDep = Annotated[Principal, Depends(get_principal)]
QueriesDep = Annotated[ConversationQueries, Depends(get_conversation_queries)]
AccessTokenDep = Annotated[str, Depends(get_access_token)]
CorrelationIdDep = Annotated[str, Depends(get_correlation_id)]
ConversationIdPath = Annotated[str, Path(min_length=1, max_length=64)]


@router.get("/conversations", operation_id="listConversations")
def list_conversations(
    request: Request,
    principal: PrincipalDep,
    queries: QueriesDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Conversas de que o colaborador participa hoje, da atividade mais recente."""

    query = validate_query(ConversationListQuery, request)
    page = queries.list_conversations(
        principal,
        cursor=query.cursor,
        limit=query.limit,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return build_success_response(
        {
            "items": [present_conversation(item) for item in page.items],
            "nextCursor": page.next_cursor,
        }
    )


@router.get("/conversations/{conversationId}", operation_id="getConversation")
def get_conversation(
    request: Request,
    conversation_id: Annotated[ConversationIdPath, Path(alias="conversationId")],
    principal: PrincipalDep,
    queries: QueriesDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Detalhe da conversa; quem nao participa hoje recebe 404 (ADR-019, revisao de 2026-12-01)."""

    validate_query(NoQuery, request)
    view = queries.get_conversation(
        principal,
        conversation_id,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return build_success_response(present_conversation(view))
