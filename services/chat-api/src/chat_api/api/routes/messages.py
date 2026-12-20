"""Rotas das mensagens: `sendMessage`, `listConversationMessages`, `markConversationRead`
e, da SPEC-031, `editMessage` e `deleteMessage`, e, da SPEC-025, `getMessageInfo`."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Body,
    Depends,
    Path,
    Request,
    Response,
    status,
)
from sura_common.responses import SuccessResponse, build_success_response

from chat_api.api.dependencies import (
    get_access_token,
    get_attachment_service,
    get_chat_settings,
    get_correlation_id,
    get_message_change_service,
    get_message_notifications,
    get_message_service,
    get_principal,
    get_profile_resolver,
    get_receipt_service,
)
from chat_api.api.schemas.message_presenter import present_datetime
from chat_api.api.schemas.messages import (
    EditMessageInput,
    MarkReadInput,
    MessagesQuery,
    SendMessageInput,
    attachment_inputs_of,
    mention_inputs_of,
    present_message,
    present_message_info,
)
from chat_api.api.schemas.saved_messages import present_listed_message
from chat_api.api.validation import NoQuery, validate_query
from chat_api.application.attachment_service import AttachmentService
from chat_api.application.message_change_service import (
    KEEP_LINK_PREVIEW,
    MessageChangeService,
)
from chat_api.application.message_service import MessageService
from chat_api.application.notification_publisher import MessageNotifications
from chat_api.application.profile_resolver import ProfileResolver
from chat_api.application.receipt_service import ReceiptService
from chat_api.domain.mention import EveryoneNotAllowedError, MentionNotParticipantError
from chat_api.domain.permissions import Principal
from chat_api.infrastructure.interaction_log import InteractionLog
from chat_api.settings import ChatSettings

router = APIRouter(prefix="/api/v1/chat", tags=["Mensagens"])

PrincipalDep = Annotated[Principal, Depends(get_principal)]
ServiceDep = Annotated[MessageService, Depends(get_message_service)]
AccessTokenDep = Annotated[str, Depends(get_access_token)]
CorrelationIdDep = Annotated[str, Depends(get_correlation_id)]


def get_interaction_log(
    settings: Annotated[ChatSettings, Depends(get_chat_settings)],
) -> InteractionLog:
    return InteractionLog(env=settings.sura_env)


InteractionLogDep = Annotated[InteractionLog, Depends(get_interaction_log)]


@contextmanager
def _logging_mention_refusal(
    log: InteractionLog, conversation_id: str, correlation_id: str
) -> Iterator[None]:
    """`chat_mention_check` so na recusa (SPEC-030, R10): o motivo, sem o texto."""

    try:
        yield
    except (MentionNotParticipantError, EveryoneNotAllowedError) as exc:
        log.mention_refused(
            correlation_id=correlation_id,
            reason=str(exc),
            conversation_id=conversation_id,
        )
        raise


ConversationIdPath = Annotated[
    str, Path(alias="conversationId", min_length=1, max_length=64)
]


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
    interaction_log: InteractionLogDep,
    background_tasks: BackgroundTasks,
    notifications: Annotated[MessageNotifications, Depends(get_message_notifications)],
) -> SuccessResponse:
    """Grava a mensagem (201) ou devolve a ja gravada com o mesmo `clientMessageId` (200).

    SPEC-028 (pesquisa R4): os avisos gravados na transacao sao publicados depois da
    resposta; a falha fica para a rotina `publish_notifications`.
    """

    validate_query(NoQuery, request)
    with _logging_mention_refusal(interaction_log, conversation_id, correlation_id):
        result = service.send_message(
            principal,
            conversation_id,
            str(body.clientMessageId),
            body.body,
            access_token=access_token,
            correlation_id=correlation_id,
            link_preview_id=(
                str(body.linkPreviewId) if body.linkPreviewId is not None else None
            ),
            kind=body.kind,
            mentions=mention_inputs_of(body.mentions),
            reply_to_message_id=(
                str(body.replyToMessageId)
                if body.replyToMessageId is not None
                else None
            ),
            thread_root_id=str(body.threadRootId)
            if body.threadRootId is not None
            else None,
            sticker_id=body.stickerId,
            attachments=attachment_inputs_of(body.attachments),
        )
    if result.notification_keys:
        background_tasks.add_task(
            notifications.publish_now, result.notification_keys, correlation_id
        )
    response.status_code = (
        status.HTTP_201_CREATED if result.created else status.HTTP_200_OK
    )
    return build_success_response(present_message(result.view))


@router.get(
    "/conversations/{conversationId}/messages", operation_id="listConversationMessages"
)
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
            "items": [present_listed_message(item) for item in page.items],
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
    correlation_id: CorrelationIdDep,
) -> Response:
    """Avanca o ultimo `seq` visto; valor menor que o gravado nao muda nada (204)."""

    validate_query(NoQuery, request)
    service.mark_conversation_read(
        principal, conversation_id, body.lastReadSeq, correlation_id=correlation_id
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- SPEC-031 (T038): edicao -----------------------------------------------------------

ChangeServiceDep = Annotated[MessageChangeService, Depends(get_message_change_service)]
# Identificador opaco (`MessageId` do contrato): o que nao for uma mensagem da conversa e
# o 404 `MESSAGE_NOT_FOUND`, inclusive o que nao for UUID.
MessageIdPath = Annotated[str, Path(alias="messageId", min_length=1, max_length=64)]


@router.patch(
    "/conversations/{conversationId}/messages/{messageId}", operation_id="editMessage"
)
def edit_message(
    request: Request,
    conversation_id: ConversationIdPath,
    message_id: MessageIdPath,
    body: Annotated[EditMessageInput, Body()],
    principal: PrincipalDep,
    service: ChangeServiceDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
    interaction_log: InteractionLogDep,
) -> SuccessResponse:
    """Troca o texto da propria mensagem (200), ou devolve como esta com o mesmo texto."""

    validate_query(NoQuery, request)
    with _logging_mention_refusal(interaction_log, conversation_id, correlation_id):
        view = service.edit_message(
            principal,
            conversation_id,
            message_id,
            body.body,
            access_token=access_token,
            correlation_id=correlation_id,
            # SPEC-032 (N12): ausente mantem a previa se o primeiro link nao mudou.
            link_preview_id=(
                (str(body.linkPreviewId) if body.linkPreviewId is not None else None)
                if body.link_preview_id_sent
                else KEEP_LINK_PREVIEW
            ),
            mentions=mention_inputs_of(body.mentions),
        )
    return build_success_response(present_message(view))


# --- SPEC-031 (T058): exclusao ---------------------------------------------------------


@router.delete(
    "/conversations/{conversationId}/messages/{messageId}", operation_id="deleteMessage"
)
def delete_message(
    request: Request,
    conversation_id: ConversationIdPath,
    message_id: MessageIdPath,
    principal: PrincipalDep,
    service: ChangeServiceDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Exclui a propria mensagem (200 com o aviso), ou devolve o aviso da ja excluida.

    Uma mensagem por pedido, sem corpo: nao ha exclusao em massa (DEC-007 q3, FR-006).
    """

    validate_query(NoQuery, request)
    view = service.delete_message(
        principal,
        conversation_id,
        message_id,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return build_success_response(present_message(view))


# --- SPEC-025 (T045): informacoes da mensagem -----------------------------------------

ReceiptServiceDep = Annotated[ReceiptService, Depends(get_receipt_service)]
ProfileResolverDep = Annotated[ProfileResolver, Depends(get_profile_resolver)]


@router.get(
    "/conversations/{conversationId}/messages/{messageId}/info",
    operation_id="getMessageInfo",
)
def get_message_info(
    request: Request,
    conversation_id: ConversationIdPath,
    message_id: MessageIdPath,
    principal: PrincipalDep,
    receipts: ReceiptServiceDep,
    profiles: ProfileResolverDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Quem recebeu e quem leu a propria mensagem, participante por participante (FR-003,
    FR-007); so o autor, nunca no canal (FR-004)."""

    validate_query(NoQuery, request)
    assert principal.user_id is not None  # `get_principal` recusa o token sem `sub`.
    view = receipts.get_message_info(
        principal.user_id,
        conversation_id,
        message_id,
        profiles=profiles,
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return build_success_response(present_message_info(view))


# --- SPEC-029 (T025): acesso ao conteudo do anexo ------------------------------------

AttachmentServiceDep = Annotated[AttachmentService, Depends(get_attachment_service)]


@router.get(
    "/conversations/{conversationId}/messages/{messageId}/attachments/{attachmentId}/url",
    operation_id="getMessageAttachmentUrl",
)
def get_message_attachment_url(
    request: Request,
    conversation_id: ConversationIdPath,
    message_id: MessageIdPath,
    attachment_id: Annotated[uuid.UUID, Path(alias="attachmentId")],
    principal: PrincipalDep,
    service: AttachmentServiceDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """URL assinada de 15 minutos do anexo, a quem le a mensagem (R5): 404 igual para "nao
    e seu" e "nao existe", 409 `FILE_IN_QUARANTINE` em verificacao."""

    validate_query(NoQuery, request)
    result = service.attachment_url(
        principal,
        conversation_id,
        message_id,
        str(attachment_id),
        access_token=access_token,
        correlation_id=correlation_id,
    )
    return build_success_response(
        {"url": result.url, "expiresAt": present_datetime(result.expires_at)}
    )
