"""Conversao dos erros do chat-api em respostas HTTP no envelope `{ success, error }`.

Codigos do contrato de Chat e do catalogo do ADR-019; as mensagens nunca ecoam o valor
recebido (ADR-011).
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy.exc import InterfaceError, OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException
from sura_common.responses import build_error_response

from chat_api.api.access_audit import record_access_denied
from chat_api.api.internal_auth import ServiceNotAllowedError
from chat_api.application.errors import (
    AttachmentInQuarantineError,
    ConversationActionNotAllowedError,
    ConversationNotFoundError,
    ConversationOwnerSuccessorRequiredError,
    ConversationUserUnavailableError,
    DependencyUnavailableError,
    InvalidCursorError,
    InvalidFieldError,
    KindNotEditableError,
    MessageCategoryLimitReachedError,
    MessageCategoryNameTakenError,
    MessageCategoryNotFoundError,
    MessageClientIdConflictError,
    MessageNotFoundError,
    MessageWindowExpiredError,
    PermissionDeniedError,
    PinnedMessagesLimitReachedError,
    TaskNotFoundError,
)
from chat_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PasswordChangeRequiredError,
    PermissionResolutionUnavailableError,
)
from chat_api.domain.attachment import InvalidAttachmentsError
from chat_api.domain.audit import AuditAction
from chat_api.domain.conversation import (
    InvalidConversationNameError,
    SameParticipantDirectConversationError,
)
from chat_api.domain.mention import (
    EveryoneNotAllowedError,
    InvalidMentionError,
    MentionNotParticipantError,
)
from chat_api.domain.message import InvalidMessageBodyError, InvalidMessageKindError
from chat_api.domain.reaction import InvalidEmojiError
from chat_api.domain.saved_messages import InvalidCategoryNameError
from chat_api.domain.sticker import InvalidStickerError

VALIDATION_ERROR_CODE = "VALIDATION_ERROR"
VALIDATION_ERROR_MESSAGE = "Um ou mais campos são inválidos."
# SPEC-030 (T037, pesquisa R3).
MENTION_NOT_ALLOWED_CODE = "MENTION_NOT_ALLOWED"
MENTION_NOT_ALLOWED_MESSAGE = "Você não pode mencionar todos nesta conversa."
MENTION_NOT_PARTICIPANT_REASON = "mention_not_participant"
# SPEC-030 (T062): figurinha e aviso de tarefa nao se editam.
KIND_NOT_EDITABLE_CODE = "KIND_NOT_EDITABLE"
KIND_NOT_EDITABLE_MESSAGE = "Esta mensagem não pode ser editada."
# SPEC-030 (T077): a tarefa do aviso nao confere, sem dizer por que (N9).
TASK_NOT_FOUND_CODE = "TASK_NOT_FOUND"
TASK_NOT_FOUND_MESSAGE = "Tarefa não encontrada."
EVERYONE_NOT_ALLOWED_REASON = "everyone_not_allowed"
AUTH_ACCESS_TOKEN_FAILED_CODE = "AUTH_ACCESS_TOKEN_FAILED"
AUTH_ACCESS_TOKEN_FAILED_MESSAGE = "Sessão inválida ou expirada."
AUTH_PASSWORD_CHANGE_REQUIRED_CODE = "AUTH_PASSWORD_CHANGE_REQUIRED"
AUTH_PASSWORD_CHANGE_REQUIRED_MESSAGE = "Troque a senha para continuar."
FORBIDDEN_CODE = "FORBIDDEN"
FORBIDDEN_MESSAGE = "Você não tem permissão para esta ação."
CONVERSATION_NOT_FOUND_CODE = "CONVERSATION_NOT_FOUND"
CONVERSATION_NOT_FOUND_MESSAGE = "Conversa não encontrada."
CONVERSATION_ACTION_NOT_ALLOWED_CODE = "CONVERSATION_ACTION_NOT_ALLOWED"
CONVERSATION_ACTION_NOT_ALLOWED_MESSAGE = (
    "Esta ação não está disponível nesta conversa."
)
CONVERSATION_USER_UNAVAILABLE_CODE = "CONVERSATION_USER_UNAVAILABLE"
CONVERSATION_USER_UNAVAILABLE_MESSAGE = "Um ou mais colegas não estão disponíveis."
CONVERSATION_OWNER_SUCCESSOR_REQUIRED_CODE = "CONVERSATION_OWNER_SUCCESSOR_REQUIRED"
CONVERSATION_OWNER_SUCCESSOR_REQUIRED_MESSAGE = "Escolha o novo dono antes de sair."
MESSAGE_CLIENT_ID_CONFLICT_CODE = "MESSAGE_CLIENT_ID_CONFLICT"
MESSAGE_CLIENT_ID_CONFLICT_MESSAGE = "Esta mensagem já foi enviada com outro conteúdo."
MESSAGE_NOT_FOUND_CODE = "MESSAGE_NOT_FOUND"
MESSAGE_NOT_FOUND_MESSAGE = "Mensagem não encontrada."
MESSAGE_WINDOW_EXPIRED_CODE = "MESSAGE_WINDOW_EXPIRED"
MESSAGE_WINDOW_EXPIRED_MESSAGE = (
    "O prazo para editar ou excluir esta mensagem terminou."
)
SERVICE_UNAVAILABLE_CODE = "SERVICE_UNAVAILABLE"
SERVICE_UNAVAILABLE_MESSAGE = "Serviço temporariamente indisponível. Tente novamente."
NOT_FOUND_CODE = "NOT_FOUND"
NOT_FOUND_MESSAGE = "Recurso não encontrado."
METHOD_NOT_ALLOWED_CODE = "METHOD_NOT_ALLOWED"
METHOD_NOT_ALLOWED_MESSAGE = "Método não permitido."


def error_response(
    status_code: int,
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> JSONResponse:
    """Monta uma resposta de erro no envelope padrao."""

    return JSONResponse(
        status_code=status_code,
        content=jsonable_encoder(build_error_response(code, message, details)),
    )


def validation_error_response(errors: list[Any]) -> JSONResponse:
    """HTTP 400 `VALIDATION_ERROR`, informando o campo recusado sem o valor (ADR-011)."""

    field = _first_field(errors)

    return error_response(
        status.HTTP_400_BAD_REQUEST,
        VALIDATION_ERROR_CODE,
        VALIDATION_ERROR_MESSAGE,
        {"field": field} if field else None,
    )


def register_error_handlers(app: FastAPI) -> None:
    """Registra no app a conversao de cada erro conhecido em resposta HTTP."""

    async def on_request_validation(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        del request
        return validation_error_response(list(exc.errors()))

    async def on_validation(request: Request, exc: ValidationError) -> JSONResponse:
        del request
        return validation_error_response(list(exc.errors()))

    async def on_token_rejected(
        request: Request, exc: AccessTokenRejectedError
    ) -> JSONResponse:
        del exc
        record_access_denied(request, AuditAction.ACCESS_TOKEN_VALIDATION_FAILED)
        return error_response(
            status.HTTP_401_UNAUTHORIZED,
            AUTH_ACCESS_TOKEN_FAILED_CODE,
            AUTH_ACCESS_TOKEN_FAILED_MESSAGE,
        )

    async def on_password_change_required(
        request: Request, exc: PasswordChangeRequiredError
    ) -> JSONResponse:
        # A sessao restrita nao e falta de permissao e nao entra na auditoria (ADR-026).
        del request, exc
        return error_response(
            status.HTTP_403_FORBIDDEN,
            AUTH_PASSWORD_CHANGE_REQUIRED_CODE,
            AUTH_PASSWORD_CHANGE_REQUIRED_MESSAGE,
        )

    async def on_forbidden(
        request: Request, exc: PermissionDeniedError
    ) -> JSONResponse:
        record_access_denied(
            request,
            AuditAction.ACCESS_FORBIDDEN,
            required_permission=exc.required_permission,
        )
        return error_response(
            status.HTTP_403_FORBIDDEN,
            FORBIDDEN_CODE,
            FORBIDDEN_MESSAGE,
            {"requiredPermission": exc.required_permission},
        )

    async def on_service_not_allowed(
        request: Request, exc: ServiceNotAllowedError
    ) -> JSONResponse:
        # O servico chamador nao esta em `x-sura-consumidor` da operacao (ADR-031).
        del request, exc
        return error_response(
            status.HTTP_403_FORBIDDEN, FORBIDDEN_CODE, FORBIDDEN_MESSAGE
        )

    async def on_conversation_not_found(
        request: Request, exc: ConversationNotFoundError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_404_NOT_FOUND,
            CONVERSATION_NOT_FOUND_CODE,
            CONVERSATION_NOT_FOUND_MESSAGE,
        )

    async def on_action_not_allowed(
        request: Request, exc: ConversationActionNotAllowedError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            CONVERSATION_ACTION_NOT_ALLOWED_CODE,
            CONVERSATION_ACTION_NOT_ALLOWED_MESSAGE,
        )

    async def on_user_unavailable(
        request: Request, exc: ConversationUserUnavailableError
    ) -> JSONResponse:
        del request
        return error_response(
            status.HTTP_409_CONFLICT,
            CONVERSATION_USER_UNAVAILABLE_CODE,
            CONVERSATION_USER_UNAVAILABLE_MESSAGE,
            {"unavailableUserIds": list(exc.user_ids)},
        )

    async def on_successor_required(
        request: Request, exc: ConversationOwnerSuccessorRequiredError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            CONVERSATION_OWNER_SUCCESSOR_REQUIRED_CODE,
            CONVERSATION_OWNER_SUCCESSOR_REQUIRED_MESSAGE,
        )

    async def on_same_participant(
        request: Request, exc: SameParticipantDirectConversationError
    ) -> JSONResponse:
        # Conversa 1 pra 1 consigo mesmo (pesquisa R6).
        del request, exc
        return validation_error_response([{"loc": ("body", "userId")}])

    async def on_invalid_field(
        request: Request, exc: InvalidFieldError
    ) -> JSONResponse:
        del request
        return validation_error_response([{"loc": ("body", exc.field)}])

    async def on_invalid_name(
        request: Request, exc: InvalidConversationNameError
    ) -> JSONResponse:
        # Nome so com espacos: o esquema ja recusa o vazio e o longo.
        del request, exc
        return validation_error_response([{"loc": ("body", "name")}])

    async def on_client_id_conflict(
        request: Request, exc: MessageClientIdConflictError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            MESSAGE_CLIENT_ID_CONFLICT_CODE,
            MESSAGE_CLIENT_ID_CONFLICT_MESSAGE,
        )

    async def on_invalid_body(
        request: Request, exc: InvalidMessageBodyError
    ) -> JSONResponse:
        # Aponta `body` sem dizer o motivo nem ecoar o texto (ADR-011).
        del request, exc
        return validation_error_response([{"loc": ("body", "body")}])

    async def on_invalid_kind(
        request: Request, exc: InvalidMessageKindError
    ) -> JSONResponse:
        # SPEC-031: `kind` fora da lista, sem ecoar o valor (ADR-011).
        del request, exc
        return validation_error_response([{"loc": ("body", "kind")}])

    async def on_invalid_sticker(
        request: Request, exc: InvalidStickerError
    ) -> JSONResponse:
        # SPEC-030 (T061): figurinha fora da lista, sem ecoar o valor (ADR-011).
        del request, exc
        return validation_error_response([{"loc": ("body", "stickerId")}])

    async def on_kind_not_editable(
        request: Request, exc: KindNotEditableError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT, KIND_NOT_EDITABLE_CODE, KIND_NOT_EDITABLE_MESSAGE
        )

    async def on_task_not_found(
        request: Request, exc: TaskNotFoundError
    ) -> JSONResponse:
        # Inexistente, de outra pessoa, antiga ou de outra conversa: a mesma resposta.
        del request, exc
        return error_response(
            status.HTTP_404_NOT_FOUND, TASK_NOT_FOUND_CODE, TASK_NOT_FOUND_MESSAGE
        )

    async def on_invalid_emoji(
        request: Request, exc: InvalidEmojiError
    ) -> JSONResponse:
        # SPEC-030 (T024): emoji recusado, sem ecoar o valor (ADR-011).
        del request, exc
        return validation_error_response([{"loc": ("body", "emoji")}])

    async def on_invalid_mention(
        request: Request, exc: InvalidMentionError
    ) -> JSONResponse:
        # SPEC-030 (R3): item fora do formato, sem ecoar o texto (ADR-011).
        del request, exc
        return validation_error_response([{"loc": ("body", "mentions")}])

    async def on_mention_not_participant(
        request: Request, exc: MentionNotParticipantError
    ) -> JSONResponse:
        # SPEC-030 (T037): sem dizer se a pessoa existe (ADR-019).
        del request, exc
        return error_response(
            status.HTTP_400_BAD_REQUEST,
            VALIDATION_ERROR_CODE,
            VALIDATION_ERROR_MESSAGE,
            {"field": "mentions", "reason": MENTION_NOT_PARTICIPANT_REASON},
        )

    async def on_everyone_not_allowed(
        request: Request, exc: EveryoneNotAllowedError
    ) -> JSONResponse:
        # SPEC-030 (T037, DEC-008 q1): `@todos` na 1 pra 1 ou de quem nao publica no canal.
        del request, exc
        return error_response(
            status.HTTP_403_FORBIDDEN,
            MENTION_NOT_ALLOWED_CODE,
            MENTION_NOT_ALLOWED_MESSAGE,
            {"reason": EVERYONE_NOT_ALLOWED_REASON},
        )

    async def on_message_not_found(
        request: Request, exc: MessageNotFoundError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_404_NOT_FOUND, MESSAGE_NOT_FOUND_CODE, MESSAGE_NOT_FOUND_MESSAGE
        )

    async def on_window_expired(
        request: Request, exc: MessageWindowExpiredError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            MESSAGE_WINDOW_EXPIRED_CODE,
            MESSAGE_WINDOW_EXPIRED_MESSAGE,
        )

    async def on_invalid_cursor(
        request: Request, exc: InvalidCursorError
    ) -> JSONResponse:
        del request, exc
        return validation_error_response([{"loc": ("query", "cursor")}])

    async def on_unavailable(request: Request, exc: Exception) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            SERVICE_UNAVAILABLE_CODE,
            SERVICE_UNAVAILABLE_MESSAGE,
        )

    async def on_http_exception(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        # Rota inexistente ou metodo errado: o envelope padrao, sem o detalhe do framework.
        del request
        if exc.status_code == status.HTTP_405_METHOD_NOT_ALLOWED:
            return error_response(
                exc.status_code, METHOD_NOT_ALLOWED_CODE, METHOD_NOT_ALLOWED_MESSAGE
            )
        return error_response(
            status.HTTP_404_NOT_FOUND, NOT_FOUND_CODE, NOT_FOUND_MESSAGE
        )

    app.add_exception_handler(RequestValidationError, on_request_validation)
    app.add_exception_handler(ValidationError, on_validation)
    app.add_exception_handler(AccessTokenRejectedError, on_token_rejected)
    app.add_exception_handler(PasswordChangeRequiredError, on_password_change_required)
    app.add_exception_handler(PermissionDeniedError, on_forbidden)
    app.add_exception_handler(ServiceNotAllowedError, on_service_not_allowed)
    app.add_exception_handler(ConversationNotFoundError, on_conversation_not_found)
    app.add_exception_handler(ConversationActionNotAllowedError, on_action_not_allowed)
    app.add_exception_handler(ConversationUserUnavailableError, on_user_unavailable)
    app.add_exception_handler(
        ConversationOwnerSuccessorRequiredError, on_successor_required
    )
    app.add_exception_handler(
        SameParticipantDirectConversationError, on_same_participant
    )
    app.add_exception_handler(InvalidFieldError, on_invalid_field)
    app.add_exception_handler(InvalidConversationNameError, on_invalid_name)
    app.add_exception_handler(InvalidCursorError, on_invalid_cursor)
    app.add_exception_handler(MessageClientIdConflictError, on_client_id_conflict)
    app.add_exception_handler(InvalidMessageBodyError, on_invalid_body)
    app.add_exception_handler(InvalidMessageKindError, on_invalid_kind)
    app.add_exception_handler(InvalidEmojiError, on_invalid_emoji)
    app.add_exception_handler(InvalidStickerError, on_invalid_sticker)
    app.add_exception_handler(TaskNotFoundError, on_task_not_found)
    app.add_exception_handler(KindNotEditableError, on_kind_not_editable)
    app.add_exception_handler(InvalidMentionError, on_invalid_mention)
    app.add_exception_handler(MentionNotParticipantError, on_mention_not_participant)
    app.add_exception_handler(EveryoneNotAllowedError, on_everyone_not_allowed)
    app.add_exception_handler(MessageNotFoundError, on_message_not_found)
    app.add_exception_handler(MessageWindowExpiredError, on_window_expired)
    app.add_exception_handler(DependencyUnavailableError, on_unavailable)
    app.add_exception_handler(PermissionResolutionUnavailableError, on_unavailable)
    # Banco do Chat fora do ar: 503 sem detalhe, e nada gravado (SPEC-024, cenario 3.5).
    app.add_exception_handler(OperationalError, on_unavailable)
    app.add_exception_handler(InterfaceError, on_unavailable)
    app.add_exception_handler(StarletteHTTPException, on_http_exception)
    register_attachment_error_handlers(app)
    register_saved_message_error_handlers(app)


_LOCATION_PREFIXES = {"body", "query", "path", "header"}


def _first_field(errors: list[Any]) -> str | None:
    for error in errors:
        location = list(error.get("loc", ()))
        # So o primeiro elemento indica de onde o campo veio; um campo pode se chamar
        # `query` ou `body`.
        if location and location[0] in _LOCATION_PREFIXES:
            location = location[1:]
        names = [part for part in location if isinstance(part, str)]
        if names:
            return names[-1]

    return None


# SPEC-034: mensagens fixadas, favoritas e categorias (contrato de Chat 0.5.0).
# `MESSAGE_NOT_FOUND_CODE` e `MESSAGE_NOT_FOUND_MESSAGE` vêm da SPEC-031, acima.

MESSAGE_CATEGORY_NOT_FOUND_CODE = "MESSAGE_CATEGORY_NOT_FOUND"
MESSAGE_CATEGORY_NOT_FOUND_MESSAGE = "Categoria não encontrada."
PINNED_MESSAGES_LIMIT_REACHED_CODE = "PINNED_MESSAGES_LIMIT_REACHED"
PINNED_MESSAGES_LIMIT_REACHED_MESSAGE = "Já há 3 mensagens fixadas."
MESSAGE_CATEGORY_NAME_TAKEN_CODE = "MESSAGE_CATEGORY_NAME_TAKEN"
MESSAGE_CATEGORY_NAME_TAKEN_MESSAGE = "Já existe uma categoria com esse nome."
MESSAGE_CATEGORY_LIMIT_REACHED_CODE = "MESSAGE_CATEGORY_LIMIT_REACHED"
MESSAGE_CATEGORY_LIMIT_REACHED_MESSAGE = "Você já tem 20 categorias."

# Erro -> (status, codigo, mensagem). Nenhum leva `details`.
_SAVED_MESSAGE_ERRORS: dict[type[Exception], tuple[int, str, str]] = {
    MessageNotFoundError: (
        status.HTTP_404_NOT_FOUND,
        MESSAGE_NOT_FOUND_CODE,
        MESSAGE_NOT_FOUND_MESSAGE,
    ),
    MessageCategoryNotFoundError: (
        status.HTTP_404_NOT_FOUND,
        MESSAGE_CATEGORY_NOT_FOUND_CODE,
        MESSAGE_CATEGORY_NOT_FOUND_MESSAGE,
    ),
    PinnedMessagesLimitReachedError: (
        status.HTTP_409_CONFLICT,
        PINNED_MESSAGES_LIMIT_REACHED_CODE,
        PINNED_MESSAGES_LIMIT_REACHED_MESSAGE,
    ),
    MessageCategoryNameTakenError: (
        status.HTTP_409_CONFLICT,
        MESSAGE_CATEGORY_NAME_TAKEN_CODE,
        MESSAGE_CATEGORY_NAME_TAKEN_MESSAGE,
    ),
    MessageCategoryLimitReachedError: (
        status.HTTP_409_CONFLICT,
        MESSAGE_CATEGORY_LIMIT_REACHED_CODE,
        MESSAGE_CATEGORY_LIMIT_REACHED_MESSAGE,
    ),
}


def register_saved_message_error_handlers(app: FastAPI) -> None:
    """Respostas dos erros da SPEC-034, chamado no fim de `register_error_handlers`."""

    async def on_saved_message_error(request: Request, exc: Exception) -> JSONResponse:
        del request
        status_code, code, message = _SAVED_MESSAGE_ERRORS[type(exc)]
        return error_response(status_code, code, message)

    async def on_invalid_category_name(
        request: Request, exc: InvalidCategoryNameError
    ) -> JSONResponse:
        # Aponta `name` sem dizer o motivo nem ecoar o nome (ADR-011).
        del request, exc
        return validation_error_response([{"loc": ("body", "name")}])

    for error_type in _SAVED_MESSAGE_ERRORS:
        app.add_exception_handler(error_type, on_saved_message_error)
    app.add_exception_handler(InvalidCategoryNameError, on_invalid_category_name)


# --- SPEC-029: anexos ----------------------------------------------------------------

# Codigo da classe Arquivos do ADR-019, reaproveitado (contracts/README.md da SPEC-029).
FILE_IN_QUARANTINE_CODE = "FILE_IN_QUARANTINE"
FILE_IN_QUARANTINE_MESSAGE = "O arquivo ainda está em verificação."


def register_attachment_error_handlers(app: FastAPI) -> None:
    """Anexo recusado (400 em `attachments`, sem dizer qual caso, R3) e anexo em
    verificacao (409 `FILE_IN_QUARANTINE`, R5)."""

    async def on_invalid_attachments(
        request: Request, exc: InvalidAttachmentsError
    ) -> JSONResponse:
        del request, exc
        return validation_error_response([{"loc": ("body", "attachments")}])

    async def on_quarantine(
        request: Request, exc: AttachmentInQuarantineError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            FILE_IN_QUARANTINE_CODE,
            FILE_IN_QUARANTINE_MESSAGE,
        )

    app.add_exception_handler(InvalidAttachmentsError, on_invalid_attachments)
    app.add_exception_handler(AttachmentInQuarantineError, on_quarantine)
