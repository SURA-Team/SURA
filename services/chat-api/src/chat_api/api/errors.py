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
    ConversationActionNotAllowedError,
    ConversationNotFoundError,
    ConversationOwnerSuccessorRequiredError,
    ConversationUserUnavailableError,
    DependencyUnavailableError,
    InvalidCursorError,
    InvalidFieldError,
    MessageClientIdConflictError,
    MessageNotFoundError,
    MessageWindowExpiredError,
    PermissionDeniedError,
)
from chat_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PasswordChangeRequiredError,
    PermissionResolutionUnavailableError,
)
from chat_api.domain.audit import AuditAction
from chat_api.domain.conversation import (
    InvalidConversationNameError,
    SameParticipantDirectConversationError,
)
from chat_api.domain.message import InvalidMessageBodyError, InvalidMessageKindError

VALIDATION_ERROR_CODE = "VALIDATION_ERROR"
VALIDATION_ERROR_MESSAGE = "Um ou mais campos são inválidos."
AUTH_ACCESS_TOKEN_FAILED_CODE = "AUTH_ACCESS_TOKEN_FAILED"
AUTH_ACCESS_TOKEN_FAILED_MESSAGE = "Sessão inválida ou expirada."
AUTH_PASSWORD_CHANGE_REQUIRED_CODE = "AUTH_PASSWORD_CHANGE_REQUIRED"
AUTH_PASSWORD_CHANGE_REQUIRED_MESSAGE = "Troque a senha para continuar."
FORBIDDEN_CODE = "FORBIDDEN"
FORBIDDEN_MESSAGE = "Você não tem permissão para esta ação."
CONVERSATION_NOT_FOUND_CODE = "CONVERSATION_NOT_FOUND"
CONVERSATION_NOT_FOUND_MESSAGE = "Conversa não encontrada."
CONVERSATION_ACTION_NOT_ALLOWED_CODE = "CONVERSATION_ACTION_NOT_ALLOWED"
CONVERSATION_ACTION_NOT_ALLOWED_MESSAGE = "Esta ação não está disponível nesta conversa."
CONVERSATION_USER_UNAVAILABLE_CODE = "CONVERSATION_USER_UNAVAILABLE"
CONVERSATION_USER_UNAVAILABLE_MESSAGE = "Um ou mais colegas não estão disponíveis."
CONVERSATION_OWNER_SUCCESSOR_REQUIRED_CODE = "CONVERSATION_OWNER_SUCCESSOR_REQUIRED"
CONVERSATION_OWNER_SUCCESSOR_REQUIRED_MESSAGE = "Escolha o novo dono antes de sair."
MESSAGE_CLIENT_ID_CONFLICT_CODE = "MESSAGE_CLIENT_ID_CONFLICT"
MESSAGE_CLIENT_ID_CONFLICT_MESSAGE = "Esta mensagem já foi enviada com outro conteúdo."
MESSAGE_NOT_FOUND_CODE = "MESSAGE_NOT_FOUND"
MESSAGE_NOT_FOUND_MESSAGE = "Mensagem não encontrada."
MESSAGE_WINDOW_EXPIRED_CODE = "MESSAGE_WINDOW_EXPIRED"
MESSAGE_WINDOW_EXPIRED_MESSAGE = "O prazo para editar ou excluir esta mensagem terminou."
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

    async def on_request_validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        del request
        return validation_error_response(list(exc.errors()))

    async def on_validation(request: Request, exc: ValidationError) -> JSONResponse:
        del request
        return validation_error_response(list(exc.errors()))

    async def on_token_rejected(request: Request, exc: AccessTokenRejectedError) -> JSONResponse:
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

    async def on_forbidden(request: Request, exc: PermissionDeniedError) -> JSONResponse:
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
        return error_response(status.HTTP_403_FORBIDDEN, FORBIDDEN_CODE, FORBIDDEN_MESSAGE)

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

    async def on_invalid_field(request: Request, exc: InvalidFieldError) -> JSONResponse:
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

    async def on_invalid_body(request: Request, exc: InvalidMessageBodyError) -> JSONResponse:
        # Aponta `body` sem dizer o motivo nem ecoar o texto (ADR-011).
        del request, exc
        return validation_error_response([{"loc": ("body", "body")}])

    async def on_invalid_kind(request: Request, exc: InvalidMessageKindError) -> JSONResponse:
        # SPEC-031: `kind` fora da lista, sem ecoar o valor (ADR-011).
        del request, exc
        return validation_error_response([{"loc": ("body", "kind")}])

    async def on_message_not_found(request: Request, exc: MessageNotFoundError) -> JSONResponse:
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

    async def on_invalid_cursor(request: Request, exc: InvalidCursorError) -> JSONResponse:
        del request, exc
        return validation_error_response([{"loc": ("query", "cursor")}])

    async def on_unavailable(request: Request, exc: Exception) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            SERVICE_UNAVAILABLE_CODE,
            SERVICE_UNAVAILABLE_MESSAGE,
        )

    async def on_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        # Rota inexistente ou metodo errado: o envelope padrao, sem o detalhe do framework.
        del request
        if exc.status_code == status.HTTP_405_METHOD_NOT_ALLOWED:
            return error_response(
                exc.status_code, METHOD_NOT_ALLOWED_CODE, METHOD_NOT_ALLOWED_MESSAGE
            )
        return error_response(status.HTTP_404_NOT_FOUND, NOT_FOUND_CODE, NOT_FOUND_MESSAGE)

    app.add_exception_handler(RequestValidationError, on_request_validation)
    app.add_exception_handler(ValidationError, on_validation)
    app.add_exception_handler(AccessTokenRejectedError, on_token_rejected)
    app.add_exception_handler(PasswordChangeRequiredError, on_password_change_required)
    app.add_exception_handler(PermissionDeniedError, on_forbidden)
    app.add_exception_handler(ServiceNotAllowedError, on_service_not_allowed)
    app.add_exception_handler(ConversationNotFoundError, on_conversation_not_found)
    app.add_exception_handler(ConversationActionNotAllowedError, on_action_not_allowed)
    app.add_exception_handler(ConversationUserUnavailableError, on_user_unavailable)
    app.add_exception_handler(ConversationOwnerSuccessorRequiredError, on_successor_required)
    app.add_exception_handler(SameParticipantDirectConversationError, on_same_participant)
    app.add_exception_handler(InvalidFieldError, on_invalid_field)
    app.add_exception_handler(InvalidConversationNameError, on_invalid_name)
    app.add_exception_handler(InvalidCursorError, on_invalid_cursor)
    app.add_exception_handler(MessageClientIdConflictError, on_client_id_conflict)
    app.add_exception_handler(InvalidMessageBodyError, on_invalid_body)
    app.add_exception_handler(InvalidMessageKindError, on_invalid_kind)
    app.add_exception_handler(MessageNotFoundError, on_message_not_found)
    app.add_exception_handler(MessageWindowExpiredError, on_window_expired)
    app.add_exception_handler(DependencyUnavailableError, on_unavailable)
    app.add_exception_handler(PermissionResolutionUnavailableError, on_unavailable)
    # Banco do Chat fora do ar: 503 sem detalhe, e nada gravado (SPEC-024, cenario 3.5).
    app.add_exception_handler(OperationalError, on_unavailable)
    app.add_exception_handler(InterfaceError, on_unavailable)
    app.add_exception_handler(StarletteHTTPException, on_http_exception)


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
