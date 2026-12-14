"""Rotas das mensagens fixadas e salvas (SPEC-034, tag "Mensagens fixadas e salvas").

O roteador e registrado no `create_app` na Base (T011). Fixar e desafixar entram com a
historia 1 (T030); favoritas e categorias, com as historias 2 e 3.

O caso de uso e montado aqui, com as dependencias de `api/dependencies.py`, para nao
mudar aquele arquivo, dividido com a SPEC-031 (plano, "Arquivos divididos com a SPEC-031").
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Request, Response, status
from sura_common.responses import SuccessResponse, build_success_response

from chat_api.api.dependencies import (
    get_access_token,
    get_chat_settings,
    get_correlation_id,
    get_principal,
    get_profile_resolver,
    get_unit_of_work,
)
from chat_api.api.schemas.saved_messages import PinMessageInput, present_pinned_messages
from chat_api.api.validation import NoQuery, validate_query
from chat_api.application.pinned_message_service import PinnedMessageService
from chat_api.application.ports.repositories import UnitOfWork
from chat_api.application.profile_resolver import ProfileResolver
from chat_api.domain.permissions import Principal
from chat_api.infrastructure.saved_messages_log import SavedMessagesLog
from chat_api.settings import ChatSettings

router = APIRouter(prefix="/api/v1/chat", tags=["Mensagens fixadas e salvas"])


def get_pinned_message_service(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    profiles: Annotated[ProfileResolver, Depends(get_profile_resolver)],
    settings: Annotated[ChatSettings, Depends(get_chat_settings)],
) -> PinnedMessageService:
    return PinnedMessageService(unit_of_work, profiles, SavedMessagesLog(env=settings.sura_env))


PrincipalDep = Annotated[Principal, Depends(get_principal)]
PinnedServiceDep = Annotated[PinnedMessageService, Depends(get_pinned_message_service)]
AccessTokenDep = Annotated[str, Depends(get_access_token)]
CorrelationIdDep = Annotated[str, Depends(get_correlation_id)]
ConversationIdPath = Annotated[str, Path(alias="conversationId", min_length=1, max_length=64)]
MessageIdPath = Annotated[str, Path(alias="messageId", min_length=1, max_length=64)]
PIN_PATH = "/conversations/{conversationId}/messages/{messageId}/pin"


@router.put(PIN_PATH, operation_id="pinMessage")
def pin_message(
    request: Request,
    conversation_id: ConversationIdPath,
    message_id: MessageIdPath,
    body: Annotated[PinMessageInput, Body()],
    principal: PrincipalDep,
    service: PinnedServiceDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Fixa a mensagem, ou troca o tempo da ja fixada; devolve as fixadas (200)."""

    validate_query(NoQuery, request)
    views = service.pin_message(
        principal,
        conversation_id,
        message_id,
        body.duration,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return build_success_response({"items": present_pinned_messages(views)})


@router.delete(PIN_PATH, operation_id="unpinMessage", status_code=status.HTTP_204_NO_CONTENT)
def unpin_message(
    request: Request,
    conversation_id: ConversationIdPath,
    message_id: MessageIdPath,
    principal: PrincipalDep,
    service: PinnedServiceDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> Response:
    """Desafixa; a mensagem que nao estava fixada tambem responde 204."""

    validate_query(NoQuery, request)
    service.unpin_message(
        principal,
        conversation_id,
        message_id,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
