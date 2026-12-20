"""Conversao dos erros do tasks-api em respostas HTTP no envelope `{ success, error }`.

Codigos do contrato de Gerenciamento de Tarefas e do catalogo do ADR-019; as mensagens
nunca ecoam o valor recebido (ADR-011).
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from sura_common.responses import build_error_response

from tasks_api.api.access_audit import record_access_denied
from tasks_api.api.internal_auth import ServiceNotAllowedError
from tasks_api.application.errors import (
    DependencyUnavailableError,
    InvalidFieldError,
    PermissionDeniedError,
    PreconditionFailedError,
    PreconditionRequiredError,
    TaskActionNotAllowedError,
    TaskNotFoundError,
    TeamNotManagerError,
)
from tasks_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PasswordChangeRequiredError,
    PermissionResolutionUnavailableError,
)
from tasks_api.domain.audit import AuditAction
from tasks_api.domain.task import (
    REASON_EMPTY_UPDATE,
    REASON_INVALID_FORMAT,
    REASON_REQUIRED,
    InvalidTaskFieldError,
)

VALIDATION_ERROR_CODE = "VALIDATION_ERROR"
VALIDATION_ERROR_MESSAGE = "Um ou mais campos são inválidos."
AUTH_ACCESS_TOKEN_FAILED_CODE = "AUTH_ACCESS_TOKEN_FAILED"
AUTH_ACCESS_TOKEN_FAILED_MESSAGE = "Sessão inválida ou expirada."
AUTH_PASSWORD_CHANGE_REQUIRED_CODE = "AUTH_PASSWORD_CHANGE_REQUIRED"
AUTH_PASSWORD_CHANGE_REQUIRED_MESSAGE = "Troque a senha para continuar."
FORBIDDEN_CODE = "FORBIDDEN"
FORBIDDEN_MESSAGE = "Você não tem permissão para esta ação."
TASK_NOT_FOUND_CODE = "TASK_NOT_FOUND"
TASK_NOT_FOUND_MESSAGE = "Tarefa não encontrada."
TASK_ACTION_NOT_ALLOWED_CODE = "TASK_ACTION_NOT_ALLOWED"
TASK_ACTION_NOT_ALLOWED_MESSAGE = "Esta ação não está disponível para esta tarefa."
TASK_TEAM_NOT_MANAGER_CODE = "TASK_TEAM_NOT_MANAGER"
TASK_TEAM_NOT_MANAGER_MESSAGE = "Você não é gestor de uma equipe."
PRECONDITION_FAILED_CODE = "PRECONDITION_FAILED"
PRECONDITION_FAILED_MESSAGE = (
    "A tarefa foi alterada por outra pessoa. Recarregue e tente novamente."
)
PRECONDITION_REQUIRED_CODE = "PRECONDITION_REQUIRED"
PRECONDITION_REQUIRED_MESSAGE = "Informe a versão da tarefa no header If-Match."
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
    """HTTP 400 `VALIDATION_ERROR`, informando o campo recusado sem o valor (ADR-011).

    O motivo segue as razoes do contrato: `required` para o campo ausente e
    `invalid_format` para o valor fora do formato. O campo desconhecido vai sem motivo, e
    a edicao sem nenhum campo, so com o motivo `empty_update`.
    """

    field, error_type = _first_field_and_type(errors)
    return field_error_response(field, _reason(error_type))


def field_error_response(field: str | None, reason: str | None = None) -> JSONResponse:
    """HTTP 400 `VALIDATION_ERROR` com `details.field` e, se houver, `details.reason`."""

    details: dict[str, str] = {}
    if field:
        details["field"] = field
    if reason:
        details["reason"] = reason

    return error_response(
        status.HTTP_400_BAD_REQUEST,
        VALIDATION_ERROR_CODE,
        VALIDATION_ERROR_MESSAGE,
        details or None,
    )


def register_error_handlers(app: FastAPI) -> None:
    """Registra no app a conversao de cada erro conhecido em resposta HTTP."""

    async def on_request_validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        del request
        return validation_error_response(list(exc.errors()))

    async def on_validation(request: Request, exc: ValidationError) -> JSONResponse:
        del request
        return validation_error_response(list(exc.errors()))

    async def on_invalid_field(
        request: Request, exc: InvalidFieldError | InvalidTaskFieldError
    ) -> JSONResponse:
        del request
        return field_error_response(exc.field, exc.reason)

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
        # Sem `details.requiredPermission`: e o servico que nao consome a operacao (ADR-031;
        # ADR-019, excecao do "Detalhe do 403").
        del request, exc
        return error_response(status.HTTP_403_FORBIDDEN, FORBIDDEN_CODE, FORBIDDEN_MESSAGE)

    async def on_task_not_found(request: Request, exc: TaskNotFoundError) -> JSONResponse:
        # A mesma resposta para a inexistente, a excluida e a que quem pede nao ve (D4).
        del request, exc
        return error_response(
            status.HTTP_404_NOT_FOUND, TASK_NOT_FOUND_CODE, TASK_NOT_FOUND_MESSAGE
        )

    async def on_action_not_allowed(
        request: Request, exc: TaskActionNotAllowedError
    ) -> JSONResponse:
        # Sem auditoria: quem pede ve a tarefa (SPEC-036, D12).
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            TASK_ACTION_NOT_ALLOWED_CODE,
            TASK_ACTION_NOT_ALLOWED_MESSAGE,
        )

    async def on_team_not_manager(request: Request, exc: TeamNotManagerError) -> JSONResponse:
        # `details` vazio: nao ha permissao a informar (excecao do ADR-019, `TeamForbidden`).
        del request, exc
        return error_response(
            status.HTTP_403_FORBIDDEN,
            TASK_TEAM_NOT_MANAGER_CODE,
            TASK_TEAM_NOT_MANAGER_MESSAGE,
        )

    async def on_precondition_failed(
        request: Request, exc: PreconditionFailedError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_412_PRECONDITION_FAILED,
            PRECONDITION_FAILED_CODE,
            PRECONDITION_FAILED_MESSAGE,
        )

    async def on_precondition_required(
        request: Request, exc: PreconditionRequiredError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_428_PRECONDITION_REQUIRED,
            PRECONDITION_REQUIRED_CODE,
            PRECONDITION_REQUIRED_MESSAGE,
        )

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
    app.add_exception_handler(InvalidFieldError, on_invalid_field)
    app.add_exception_handler(InvalidTaskFieldError, on_invalid_field)
    app.add_exception_handler(AccessTokenRejectedError, on_token_rejected)
    app.add_exception_handler(PasswordChangeRequiredError, on_password_change_required)
    app.add_exception_handler(PermissionDeniedError, on_forbidden)
    app.add_exception_handler(ServiceNotAllowedError, on_service_not_allowed)
    app.add_exception_handler(TaskNotFoundError, on_task_not_found)
    app.add_exception_handler(TaskActionNotAllowedError, on_action_not_allowed)
    app.add_exception_handler(TeamNotManagerError, on_team_not_manager)
    app.add_exception_handler(PreconditionFailedError, on_precondition_failed)
    app.add_exception_handler(PreconditionRequiredError, on_precondition_required)
    app.add_exception_handler(DependencyUnavailableError, on_unavailable)
    app.add_exception_handler(PermissionResolutionUnavailableError, on_unavailable)
    app.add_exception_handler(StarletteHTTPException, on_http_exception)


_LOCATION_PREFIXES = {"body", "query", "path", "header"}


# Tipos de erro do Pydantic que nao viram motivo: o campo desconhecido e o JSON invalido.
_TYPES_WITHOUT_REASON = {"extra_forbidden", "json_invalid"}


def _reason(error_type: str | None) -> str | None:
    if error_type is None or error_type in _TYPES_WITHOUT_REASON:
        return None
    if error_type == "missing":
        return REASON_REQUIRED
    if error_type == REASON_EMPTY_UPDATE:
        return REASON_EMPTY_UPDATE
    return REASON_INVALID_FORMAT


def _first_field_and_type(errors: list[Any]) -> tuple[str | None, str | None]:
    field = _first_field(errors)
    error_type = errors[0].get("type") if errors else None
    return field, error_type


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
