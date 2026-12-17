"""Rotas das conversas: `listConversations`, `getConversation` e `openDirectConversation`."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Request, Response, status
from sura_common.responses import SuccessResponse, build_success_response

from chat_api.api.dependencies import (
    get_access_token,
    get_conversation_queries,
    get_conversation_request_service,
    get_correlation_id,
    get_direct_conversation_service,
    get_group_and_channel_service,
    get_principal,
)
from chat_api.api.schemas.conversations import (
    ChannelInput,
    ConversationListQuery,
    DirectConversationInput,
    GroupInput,
    present_conversation,
)
from chat_api.api.validation import NoQuery, validate_query
from chat_api.application.conversation_queries import ConversationQueries
from chat_api.application.conversation_request_service import ConversationRequestService
from chat_api.application.direct_conversation_service import DirectConversationService
from chat_api.application.group_and_channel_service import GroupAndChannelService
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
    """Conversas de que o colaborador participa ou participou, da atividade mais recente."""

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
    """Detalhe da conversa; so quem nunca participou recebe 404 (SPEC-026; ADR-042, item 6)."""

    validate_query(NoQuery, request)
    view = queries.get_conversation(
        principal,
        conversation_id,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return build_success_response(present_conversation(view))


@router.post("/direct-conversations", operation_id="openDirectConversation")
def open_direct_conversation(
    request: Request,
    response: Response,
    body: Annotated[DirectConversationInput, Body()],
    principal: PrincipalDep,
    service: Annotated[DirectConversationService, Depends(get_direct_conversation_service)],
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Devolve a conversa 1 pra 1 com o colega (200) ou a cria (201); uma por par (FR-002)."""

    validate_query(NoQuery, request)
    result = service.open(
        principal, body.userId, access_token=access_token, correlation_id=correlation_id
    )
    response.status_code = status.HTTP_201_CREATED if result.created else status.HTTP_200_OK
    return build_success_response(present_conversation(result.conversation))


@router.post("/groups", operation_id="createGroup", status_code=status.HTTP_201_CREATED)
def create_group(
    request: Request,
    body: Annotated[GroupInput, Body()],
    principal: PrincipalDep,
    service: Annotated[GroupAndChannelService, Depends(get_group_and_channel_service)],
    queries: QueriesDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Cria o grupo; quem cria e o dono (DEC-003 q4)."""

    validate_query(NoQuery, request)
    conversation_id = service.create_group(
        principal, body.name, body.participantIds, correlation_id
    )
    view = queries.get_conversation(
        principal, conversation_id, access_token=access_token, correlation_id=correlation_id
    )
    return build_success_response(present_conversation(view))


@router.post("/channels", operation_id="createChannel", status_code=status.HTTP_201_CREATED)
def create_channel(
    request: Request,
    body: Annotated[ChannelInput, Body()],
    principal: PrincipalDep,
    service: Annotated[GroupAndChannelService, Depends(get_group_and_channel_service)],
    queries: QueriesDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Cria o canal manual; exige `chat.channels.create` (DEC-003 q4)."""

    validate_query(NoQuery, request)
    conversation_id = service.create_channel(
        principal, body.name, body.participantIds, body.publisherIds, correlation_id
    )
    view = queries.get_conversation(
        principal, conversation_id, access_token=access_token, correlation_id=correlation_id
    )
    return build_success_response(present_conversation(view))


@router.post(
    "/conversations/{conversationId}/continuation",
    operation_id="authorizeConversationContinuation",
    status_code=status.HTTP_204_NO_CONTENT,
)
def authorize_conversation_continuation(
    request: Request,
    conversation_id: Annotated[ConversationIdPath, Path(alias="conversationId")],
    principal: PrincipalDep,
    service: Annotated[ConversationRequestService, Depends(get_conversation_request_service)],
    correlation_id: CorrelationIdDep,
) -> Response:
    """A pessoa restrita libera o outro lado a escrever (SPEC-023, DEC-015 q5)."""

    validate_query(NoQuery, request)
    service.authorize_continuation(principal, conversation_id, correlation_id=correlation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
