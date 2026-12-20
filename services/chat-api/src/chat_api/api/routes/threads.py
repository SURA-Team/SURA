"""Rota da thread (SPEC-030, T052; pesquisa R5): `listThreadMessages`.

O envio da resposta em thread e o `sendMessage` com `threadRootId`, em `messages.py`.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request
from sura_common.responses import SuccessResponse, build_success_response

from chat_api.api.dependencies import (
    get_access_token,
    get_chat_settings,
    get_correlation_id,
    get_principal,
    get_profile_resolver,
    get_unit_of_work,
)
from chat_api.api.schemas.threads import ThreadQuery, present_thread_page
from chat_api.api.validation import validate_query
from chat_api.application.ports.repositories import UnitOfWork
from chat_api.application.profile_resolver import ProfileResolver
from chat_api.application.thread_service import ThreadService
from chat_api.domain.permissions import Principal
from chat_api.settings import ChatSettings

router = APIRouter(prefix="/api/v1/chat", tags=["Reações, respostas e tarefas"])


def get_thread_service(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    profiles: Annotated[ProfileResolver, Depends(get_profile_resolver)],
    settings: Annotated[ChatSettings, Depends(get_chat_settings)],
) -> ThreadService:
    return ThreadService(
        unit_of_work, profiles, edit_window_seconds=settings.message_edit_window_seconds
    )


ConversationIdPath = Annotated[str, Path(alias="conversationId", min_length=1, max_length=64)]
MessageIdPath = Annotated[str, Path(alias="messageId", min_length=1, max_length=64)]
THREAD_PATH = "/conversations/{conversationId}/messages/{messageId}/thread"


@router.get(THREAD_PATH, operation_id="listThreadMessages")
def list_thread_messages(
    request: Request,
    conversation_id: ConversationIdPath,
    message_id: MessageIdPath,
    principal: Annotated[Principal, Depends(get_principal)],
    service: Annotated[ThreadService, Depends(get_thread_service)],
    access_token: Annotated[str, Depends(get_access_token)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> SuccessResponse:
    """A mensagem que abre a thread e uma pagina de respostas (200)."""

    query = validate_query(ThreadQuery, request)
    view = service.list_thread_messages(
        principal,
        conversation_id,
        message_id,
        cursor=query.cursor,
        limit=query.limit,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return build_success_response(present_thread_page(view))
