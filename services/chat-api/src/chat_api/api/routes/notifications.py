"""Rotas do total de não lidas e do silêncio (SPEC-028, tag "Não lidas e silêncio"):
`getChatUnreadSummary`, `muteConversation` e `unmuteConversation`.

O caso de uso é montado aqui, com as dependências de `api/dependencies.py`, sem mudar
aquele arquivo, dividido com outras specs.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Request, Response, status
from sura_common.responses import SuccessResponse, build_success_response

from chat_api.api.dependencies import (
    get_correlation_id,
    get_principal,
    get_unit_of_work,
)
from chat_api.api.schemas.notifications import (
    MuteConversationInput,
    present_mute,
    present_unread_summary,
)
from chat_api.api.validation import NoQuery, validate_query
from chat_api.application.notification_state_service import NotificationStateService
from chat_api.application.ports.repositories import UnitOfWork
from chat_api.domain.permissions import Principal

router = APIRouter(prefix="/api/v1/chat", tags=["Não lidas e silêncio"])


def get_notification_state_service(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
) -> NotificationStateService:
    return NotificationStateService(unit_of_work)


PrincipalDep = Annotated[Principal, Depends(get_principal)]
ServiceDep = Annotated[NotificationStateService, Depends(get_notification_state_service)]
CorrelationIdDep = Annotated[str, Depends(get_correlation_id)]
ConversationIdPath = Annotated[str, Path(alias="conversationId", min_length=1, max_length=64)]
MUTE_PATH = "/conversations/{conversationId}/mute"


@router.get("/unread-summary", operation_id="getChatUnreadSummary")
def get_chat_unread_summary(
    request: Request, principal: PrincipalDep, service: ServiceDep
) -> SuccessResponse:
    """Total de não lidas, sem as silenciadas e sem Solicitações (200)."""

    validate_query(NoQuery, request)
    return build_success_response(present_unread_summary(service.unread_total(principal)))


@router.put(MUTE_PATH, operation_id="muteConversation")
def mute_conversation(
    request: Request,
    conversation_id: ConversationIdPath,
    body: Annotated[MuteConversationInput, Body()],
    principal: PrincipalDep,
    service: ServiceDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Silencia pelo período pedido, substituindo o silêncio anterior (200)."""

    validate_query(NoQuery, request)
    mute = service.mute(
        principal, conversation_id, body.duration, correlation_id=correlation_id
    )
    return build_success_response(present_mute(mute))


@router.delete(
    MUTE_PATH, operation_id="unmuteConversation", status_code=status.HTTP_204_NO_CONTENT
)
def unmute_conversation(
    request: Request,
    conversation_id: ConversationIdPath,
    principal: PrincipalDep,
    service: ServiceDep,
    correlation_id: CorrelationIdDep,
) -> Response:
    """Tira o silêncio; a conversa que não estava silenciada também responde 204."""

    validate_query(NoQuery, request)
    service.unmute(principal, conversation_id, correlation_id=correlation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
