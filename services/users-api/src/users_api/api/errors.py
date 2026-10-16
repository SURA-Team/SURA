"""Conversao dos erros do users-api em respostas HTTP no envelope padrao.

Codigos do catalogo do ADR-019; as mensagens nunca ecoam o valor recebido (ADR-011).
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sura_common.responses import build_error_response

from users_api.application.errors import PermissionDeniedError, UserNotFoundError
from users_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PasswordChangeRequiredError,
    PermissionResolutionUnavailableError,
)

VALIDATION_ERROR_CODE = "VALIDATION_ERROR"
VALIDATION_ERROR_MESSAGE = "Um ou mais campos são inválidos."
USER_NOT_FOUND_CODE = "USER_NOT_FOUND"
USER_NOT_FOUND_MESSAGE = "Usuário não encontrado."
AUTH_ACCESS_TOKEN_FAILED_CODE = "AUTH_ACCESS_TOKEN_FAILED"
AUTH_ACCESS_TOKEN_FAILED_MESSAGE = "Sessão inválida ou expirada."
AUTH_PASSWORD_CHANGE_REQUIRED_CODE = "AUTH_PASSWORD_CHANGE_REQUIRED"
AUTH_PASSWORD_CHANGE_REQUIRED_MESSAGE = "Troque sua senha para continuar."
FORBIDDEN_CODE = "FORBIDDEN"
FORBIDDEN_MESSAGE = "Você não tem permissão para realizar esta ação."
SERVICE_UNAVAILABLE_CODE = "SERVICE_UNAVAILABLE"
SERVICE_UNAVAILABLE_MESSAGE = "Serviço temporariamente indisponível. Tente novamente."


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
    """HTTP 400 `VALIDATION_ERROR`, informando o campo recusado sem o valor."""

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

    async def on_not_found(request: Request, exc: UserNotFoundError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_404_NOT_FOUND,
            USER_NOT_FOUND_CODE,
            USER_NOT_FOUND_MESSAGE,
        )

    async def on_token_rejected(request: Request, exc: AccessTokenRejectedError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_401_UNAUTHORIZED,
            AUTH_ACCESS_TOKEN_FAILED_CODE,
            AUTH_ACCESS_TOKEN_FAILED_MESSAGE,
        )

    async def on_password_change_required(
        request: Request, exc: PasswordChangeRequiredError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_403_FORBIDDEN,
            AUTH_PASSWORD_CHANGE_REQUIRED_CODE,
            AUTH_PASSWORD_CHANGE_REQUIRED_MESSAGE,
        )

    async def on_forbidden(request: Request, exc: PermissionDeniedError) -> JSONResponse:
        del request
        return error_response(
            status.HTTP_403_FORBIDDEN,
            FORBIDDEN_CODE,
            FORBIDDEN_MESSAGE,
            {"requiredPermission": exc.required_permission},
        )

    async def on_permission_unavailable(
        request: Request, exc: PermissionResolutionUnavailableError
    ) -> JSONResponse:
        # Fail closed: sem a Auth API, a operacao nao e feita (ADR-007).
        del request, exc
        return error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            SERVICE_UNAVAILABLE_CODE,
            SERVICE_UNAVAILABLE_MESSAGE,
        )

    app.add_exception_handler(RequestValidationError, on_request_validation)
    app.add_exception_handler(ValidationError, on_validation)
    app.add_exception_handler(UserNotFoundError, on_not_found)
    app.add_exception_handler(AccessTokenRejectedError, on_token_rejected)
    app.add_exception_handler(PasswordChangeRequiredError, on_password_change_required)
    app.add_exception_handler(PermissionDeniedError, on_forbidden)
    app.add_exception_handler(PermissionResolutionUnavailableError, on_permission_unavailable)


def _first_field(errors: list[Any]) -> str | None:
    for error in errors:
        location = [part for part in error.get("loc", ()) if isinstance(part, str)]
        names = [part for part in location if part not in {"body", "query", "path", "header"}]
        if names:
            return names[-1]

    return None
