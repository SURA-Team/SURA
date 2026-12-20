"""Rotas do aviso de tarefa e da referencia a mensagem (SPEC-030, T076; tag "Reacoes,
respostas e tarefas" do Contrato OpenAPI de Chat): `publishTaskNotice` e
`getMessageReference`."""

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
    get_tasks_client,
    get_unit_of_work,
)
from chat_api.api.schemas.messages import present_message
from chat_api.api.schemas.task_notices import (
    PublishTaskNoticeInput,
    present_message_reference,
)
from chat_api.api.validation import NoQuery, validate_query
from chat_api.application.message_service import MessageService
from chat_api.application.ports.repositories import UnitOfWork
from chat_api.application.ports.tasks_client import TasksClient
from chat_api.application.task_notice_service import TaskNoticeService
from chat_api.domain.permissions import Principal
from chat_api.infrastructure.interaction_log import InteractionLog
from chat_api.settings import ChatSettings

router = APIRouter(prefix="/api/v1/chat", tags=["Reações, respostas e tarefas"])


def get_task_notice_service(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    sending: Annotated[MessageService, Depends(get_message_service)],
    tasks: Annotated[TasksClient, Depends(get_tasks_client)],
    settings: Annotated[ChatSettings, Depends(get_chat_settings)],
) -> TaskNoticeService:
    return TaskNoticeService(unit_of_work, sending, tasks, InteractionLog(env=settings.sura_env))


PrincipalDep = Annotated[Principal, Depends(get_principal)]
ServiceDep = Annotated[TaskNoticeService, Depends(get_task_notice_service)]
AccessTokenDep = Annotated[str, Depends(get_access_token)]
CorrelationIdDep = Annotated[str, Depends(get_correlation_id)]
ConversationIdPath = Annotated[str, Path(alias="conversationId", min_length=1, max_length=64)]
MessageIdPath = Annotated[str, Path(alias="messageId", min_length=1, max_length=64)]


@router.get(
    "/conversations/{conversationId}/messages/{messageId}/reference",
    operation_id="getMessageReference",
)
def get_message_reference(
    request: Request,
    conversation_id: ConversationIdPath,
    message_id: MessageIdPath,
    principal: PrincipalDep,
    service: ServiceDep,
) -> SuccessResponse:
    """Se a mensagem existe para a pessoa e em que situacao, sem o conteudo (N10)."""

    validate_query(NoQuery, request)
    view = service.get_message_reference(principal, conversation_id, message_id)
    return build_success_response(present_message_reference(view))


@router.post("/conversations/{conversationId}/task-notices", operation_id="publishTaskNotice")
def publish_task_notice(
    request: Request,
    response: Response,
    conversation_id: ConversationIdPath,
    body: Annotated[PublishTaskNoticeInput, Body()],
    principal: PrincipalDep,
    service: ServiceDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Publica o aviso (201) ou devolve o ja publicado para a mesma tarefa (200)."""

    validate_query(NoQuery, request)
    result = service.publish(
        principal,
        conversation_id,
        body.taskId,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    response.status_code = status.HTTP_201_CREATED if result.created else status.HTTP_200_OK
    return build_success_response(present_message(result.view))
