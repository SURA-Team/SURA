"""Rotas das mensagens: `sendMessage`, `listConversationMessages` e `markConversationRead`."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Request, Response, status
from sura_common.responses import SuccessResponse, build_success_response

from chat_api.api.dependencies import (
    get_access_token,
    get_correlation_id,
    get_message_service,
    get_principal,
)
from chat_api.api.schemas.messages import (
    MarkReadInput,
    MessagesQuery,
    SendMessageInput,
    present_message,
)
from chat_api.api.validation import NoQuery, validate_query
from chat_api.application.message_service import MessageService
from chat_api.domain.permissions import Principal

router = APIRouter(prefix="/api/v1/chat", tags=["Mensagens"])

PrincipalDep = Annotated[Principal, Depends(get_principal)]
ServiceDep = Annotated[MessageService, Depends(get_message_service)]
AccessTokenDep = Annotated[str, Depends(get_access_token)]
CorrelationIdDep = Annotated[str, Depends(get_correlation_id)]
ConversationIdPath = Annotated[str, Path(alias="conversationId", min_length=1, max_length=64)]


@router.post("/conversations/{conversationId}/messages", operation_id="sendMessage")
def send_message(
    request: Request,
    response: Response,
    conversation_id: ConversationIdPath,
    body: Annotated[SendMessageInput, Body()],
    principal: PrincipalDep,
    service: ServiceDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Grava a mensagem (201) ou devolve a ja gravada com o mesmo `clientMessageId` (200)."""

    validate_query(NoQuery, request)
    result = service.send_message(
        principal,
        conversation_id,
        str(body.clientMessageId),
        body.body,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    response.status_code = status.HTTP_201_CREATED if result.created else status.HTTP_200_OK
    return build_success_response(present_message(result.view))


@router.get("/conversations/{conversationId}/messages", operation_id="listConversationMessages")
def list_conversation_messages(
    request: Request,
    conversation_id: ConversationIdPath,
    principal: PrincipalDep,
    service: ServiceDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Janela de mensagens dos periodos da pessoa, em ordem crescente de `seq` (SPEC-026)."""

    query = validate_query(MessagesQuery, request)
    page = service.list_conversation_messages(
        principal,
        conversation_id,
        window=query.window(),
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return build_success_response(
        {
            "items": [present_message(item) for item in page.items],
            "hasMore": page.has_more,
            "hasMoreBefore": page.has_more_before,
            "hasMoreAfter": page.has_more_after,
        }
    )


@router.post(
    "/conversations/{conversationId}/read",
    operation_id="markConversationRead",
    status_code=status.HTTP_204_NO_CONTENT,
)
def mark_conversation_read(
    request: Request,
    conversation_id: ConversationIdPath,
    body: Annotated[MarkReadInput, Body()],
    principal: PrincipalDep,
    service: ServiceDep,
) -> Response:
    """Avanca o ultimo `seq` visto; valor menor que o gravado nao muda nada (204)."""

    validate_query(NoQuery, request)
    service.mark_conversation_read(principal, conversation_id, body.lastReadSeq)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
