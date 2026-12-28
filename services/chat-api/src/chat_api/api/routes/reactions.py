"""Rotas das reacoes (SPEC-030, T024; tag "Reacoes, respostas e tarefas" do Contrato OpenAPI
de Chat): `setMessageReaction`, `removeMessageReaction` e `listMessageReactions`.

O caso de uso e montado aqui, com as dependencias de `api/dependencies.py`, como nas
rotas da SPEC-034.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Request, Response, status
from sura_common.responses import SuccessResponse, build_success_response

from chat_api.api.dependencies import (
    get_access_token,
    get_chat_settings,
    get_correlation_id,
    get_message_service,
    get_principal,
    get_profile_resolver,
    get_unit_of_work,
)
from chat_api.api.schemas.messages import present_message
from chat_api.api.schemas.reactions import (
    ReactionsQuery,
    SetReactionInput,
    present_reaction_list,
)
from chat_api.api.validation import NoQuery, validate_query
from chat_api.application.message_service import MessageService
from chat_api.application.ports.repositories import UnitOfWork
from chat_api.application.profile_resolver import ProfileResolver
from chat_api.application.reaction_service import ReactionService
from chat_api.domain.permissions import Principal
from chat_api.infrastructure.interaction_log import InteractionLog
from chat_api.settings import ChatSettings

router = APIRouter(prefix="/api/v1/chat", tags=["Reações, respostas e tarefas"])


def get_reaction_service(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    profiles: Annotated[ProfileResolver, Depends(get_profile_resolver)],
    sending: Annotated[MessageService, Depends(get_message_service)],
    settings: Annotated[ChatSettings, Depends(get_chat_settings)],
) -> ReactionService:
    return ReactionService(
        unit_of_work,
        profiles,
        sending,
        InteractionLog(env=settings.sura_env),
        edit_window_seconds=settings.message_edit_window_seconds,
    )


PrincipalDep = Annotated[Principal, Depends(get_principal)]
ReactionServiceDep = Annotated[ReactionService, Depends(get_reaction_service)]
AccessTokenDep = Annotated[str, Depends(get_access_token)]
CorrelationIdDep = Annotated[str, Depends(get_correlation_id)]
ConversationIdPath = Annotated[str, Path(alias="conversationId", min_length=1, max_length=64)]
MessageIdPath = Annotated[str, Path(alias="messageId", min_length=1, max_length=64)]
REACTION_PATH = "/conversations/{conversationId}/messages/{messageId}/reaction"
REACTIONS_PATH = "/conversations/{conversationId}/messages/{messageId}/reactions"


@router.put(REACTION_PATH, operation_id="setMessageReaction")
def set_message_reaction(
    request: Request,
    conversation_id: ConversationIdPath,
    message_id: MessageIdPath,
    body: Annotated[SetReactionInput, Body()],
    principal: PrincipalDep,
    service: ReactionServiceDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Reage ou troca a reacao; devolve a mensagem como a pessoa a ve (200)."""

    validate_query(NoQuery, request)
    view = service.set_reaction(
        principal,
        conversation_id,
        message_id,
        body.emoji,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return build_success_response(present_message(view))


@router.delete(
    REACTION_PATH,
    operation_id="removeMessageReaction",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_message_reaction(
    request: Request,
    conversation_id: ConversationIdPath,
    message_id: MessageIdPath,
    principal: PrincipalDep,
    service: ReactionServiceDep,
    correlation_id: CorrelationIdDep,
) -> Response:
    """Retira a reacao; sem reacao da pessoa, tambem 204."""

    validate_query(NoQuery, request)
    service.remove_reaction(
        principal, conversation_id, message_id, correlation_id=correlation_id
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(REACTIONS_PATH, operation_id="listMessageReactions")
def list_message_reactions(
    request: Request,
    conversation_id: ConversationIdPath,
    message_id: MessageIdPath,
    principal: PrincipalDep,
    service: ReactionServiceDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Quem reagiu, da reacao mais recente para a mais antiga, e o total por emoji."""

    query = validate_query(ReactionsQuery, request)
    view = service.list_reactions(
        principal,
        conversation_id,
        message_id,
        emoji=query.emoji,
        cursor=query.cursor,
        limit=query.limit,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return build_success_response(present_reaction_list(view))
