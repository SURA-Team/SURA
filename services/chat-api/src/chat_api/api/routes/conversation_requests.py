"""Rotas de Solicitacoes (SPEC-023): lista, contador, aceitar, arquivar e excluir."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request, Response, status
from sura_common.responses import SuccessResponse, build_success_response

from chat_api.api.dependencies import (
    get_access_token,
    get_conversation_request_queries,
    get_conversation_request_service,
    get_correlation_id,
    get_principal,
)
from chat_api.api.schemas.conversations import (
    ConversationRequestListQuery,
    present_conversation_request,
)
from chat_api.api.validation import NoQuery, validate_query
from chat_api.application.conversation_request_queries import ConversationRequestQueries
from chat_api.application.conversation_request_service import ConversationRequestService
from chat_api.domain.permissions import Principal

router = APIRouter(prefix="/api/v1/chat/conversation-requests", tags=["Solicitações"])

PrincipalDep = Annotated[Principal, Depends(get_principal)]
QueriesDep = Annotated[ConversationRequestQueries, Depends(get_conversation_request_queries)]
ServiceDep = Annotated[ConversationRequestService, Depends(get_conversation_request_service)]
AccessTokenDep = Annotated[str, Depends(get_access_token)]
CorrelationIdDep = Annotated[str, Depends(get_correlation_id)]
ConversationIdPath = Annotated[str, Path(alias="conversationId", min_length=1, max_length=64)]


@router.get("", operation_id="listConversationRequests")
def list_conversation_requests(
    request: Request,
    principal: PrincipalDep,
    queries: QueriesDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Solicitacoes (`inbox`) ou Solicitacoes Arquivadas (`archived`)."""

    query = validate_query(ConversationRequestListQuery, request)
    page = queries.list_requests(
        principal,
        folder=query.folder,
        cursor=query.cursor,
        limit=query.limit,
        access_token=access_token,
        correlation_id=correlation_id,
        # Busca pelo nome de quem enviou e filtro Sede ou Hotel (historia 3).
        search=query.search,
        property_type=query.propertyType,
    )
    return build_success_response(
        {
            "items": [present_conversation_request(item) for item in page.items],
            "nextCursor": page.next_cursor,
        }
    )


@router.get("/summary", operation_id="getConversationRequestsSummary")
def get_conversation_requests_summary(
    request: Request, principal: PrincipalDep, queries: QueriesDep
) -> SuccessResponse:
    """`pendingCount`: o contador da lista principal (frame CHAT 23.01)."""

    validate_query(NoQuery, request)
    return build_success_response({"pendingCount": queries.pending_count(principal)})


@router.post(
    "/{conversationId}/accept",
    operation_id="acceptConversationRequest",
    status_code=status.HTTP_204_NO_CONTENT,
)
def accept_conversation_request(
    request: Request,
    conversation_id: ConversationIdPath,
    principal: PrincipalDep,
    service: ServiceDep,
    correlation_id: CorrelationIdDep,
) -> Response:
    validate_query(NoQuery, request)
    service.accept(principal, conversation_id, correlation_id=correlation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{conversationId}/archive",
    operation_id="archiveConversationRequest",
    status_code=status.HTTP_204_NO_CONTENT,
)
def archive_conversation_request(
    request: Request,
    conversation_id: ConversationIdPath,
    principal: PrincipalDep,
    service: ServiceDep,
    correlation_id: CorrelationIdDep,
) -> Response:
    validate_query(NoQuery, request)
    service.archive(principal, conversation_id, correlation_id=correlation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete(
    "/{conversationId}",
    operation_id="deleteConversationRequest",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_conversation_request(
    request: Request,
    conversation_id: ConversationIdPath,
    principal: PrincipalDep,
    service: ServiceDep,
    correlation_id: CorrelationIdDep,
) -> Response:
    validate_query(NoQuery, request)
    service.delete(principal, conversation_id, correlation_id=correlation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
