"""Rotas dos participantes e do historico de grupos e canais (historia 3)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Request, Response, status
from sura_common.responses import SuccessResponse, build_success_response

from chat_api.api.dependencies import (
    get_access_token,
    get_conversation_details_queries,
    get_correlation_id,
    get_group_and_channel_service,
    get_principal,
)
from chat_api.api.schemas.conversations import (
    AddParticipantsInput,
    ConversationListQuery,
    LeaveInput,
    PageQuery,
    ParticipantUpdateInput,
    present_history_item,
    present_participant,
)
from chat_api.api.validation import NoQuery, validate_query
from chat_api.application.conversation_queries import ConversationDetailsQueries
from chat_api.application.group_and_channel_service import GroupAndChannelService
from chat_api.domain.permissions import Principal

router = APIRouter(prefix="/api/v1/chat/conversations/{conversationId}", tags=["Participantes"])

PrincipalDep = Annotated[Principal, Depends(get_principal)]
ServiceDep = Annotated[GroupAndChannelService, Depends(get_group_and_channel_service)]
DetailsDep = Annotated[ConversationDetailsQueries, Depends(get_conversation_details_queries)]
AccessTokenDep = Annotated[str, Depends(get_access_token)]
CorrelationIdDep = Annotated[str, Depends(get_correlation_id)]
ConversationIdPath = Annotated[str, Path(alias="conversationId", min_length=1, max_length=64)]
UserIdPath = Annotated[str, Path(alias="userId", min_length=1, max_length=64)]


@router.get("/participants", operation_id="listConversationParticipants")
def list_participants(
    request: Request,
    conversation_id: ConversationIdPath,
    principal: PrincipalDep,
    queries: DetailsDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Participantes vigentes: o dono primeiro e os demais pela entrada."""

    query = validate_query(PageQuery, request)
    page = queries.list_participants(
        principal,
        conversation_id,
        page=query.page,
        page_size=query.pageSize,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return build_success_response(
        {
            "items": [present_participant(item) for item in page.items],
            "pagination": {
                "page": page.page,
                "pageSize": page.page_size,
                "totalItems": page.total_items,
                "totalPages": page.total_pages,
            },
        }
    )


@router.post(
    "/participants",
    operation_id="addConversationParticipants",
    status_code=status.HTTP_204_NO_CONTENT,
)
def add_participants(
    request: Request,
    conversation_id: ConversationIdPath,
    body: Annotated[AddParticipantsInput, Body()],
    principal: PrincipalDep,
    service: ServiceDep,
    correlation_id: CorrelationIdDep,
) -> Response:
    validate_query(NoQuery, request)
    service.add_participants(
        principal, conversation_id, body.userIds, body.canPublish, correlation_id
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch(
    "/participants/{userId}",
    operation_id="updateConversationParticipant",
    status_code=status.HTTP_204_NO_CONTENT,
)
def update_participant(
    request: Request,
    conversation_id: ConversationIdPath,
    user_id: UserIdPath,
    body: Annotated[ParticipantUpdateInput, Body()],
    principal: PrincipalDep,
    service: ServiceDep,
    correlation_id: CorrelationIdDep,
) -> Response:
    """Libera ou retira a publicacao de um participante do canal manual."""

    validate_query(NoQuery, request)
    service.update_publisher(principal, conversation_id, user_id, body.canPublish, correlation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete(
    "/participants/{userId}",
    operation_id="removeConversationParticipant",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_participant(
    request: Request,
    conversation_id: ConversationIdPath,
    user_id: UserIdPath,
    principal: PrincipalDep,
    service: ServiceDep,
    correlation_id: CorrelationIdDep,
) -> Response:
    validate_query(NoQuery, request)
    service.remove_participant(principal, conversation_id, user_id, correlation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/leave", operation_id="leaveConversation", status_code=status.HTTP_204_NO_CONTENT)
def leave_conversation(
    request: Request,
    conversation_id: ConversationIdPath,
    principal: PrincipalDep,
    service: ServiceDep,
    correlation_id: CorrelationIdDep,
    body: Annotated[LeaveInput | None, Body()] = None,
) -> Response:
    validate_query(NoQuery, request)
    service.leave(principal, conversation_id, body.newOwnerId if body else None, correlation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/history", operation_id="listConversationHistory")
def list_history(
    request: Request,
    conversation_id: ConversationIdPath,
    principal: PrincipalDep,
    queries: DetailsDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Historico dentro dos periodos de quem consulta (DEC-017 q3), por cursor."""

    query = validate_query(ConversationListQuery, request)
    page = queries.list_history(
        principal,
        conversation_id,
        cursor=query.cursor,
        limit=query.limit,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return build_success_response(
        {
            "items": [present_history_item(item) for item in page.items],
            "nextCursor": page.next_cursor,
        }
    )
