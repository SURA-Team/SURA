"""Conversao dos erros do users-api em respostas HTTP no envelope padrao.

Codigos do catalogo do ADR-019; as mensagens nunca ecoam o valor recebido (ADR-011).
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sura_common.responses import build_error_response

from users_api.application.errors import (
    AuthorizationCacheUnavailableError,
    InvalidCatalogError,
    UserInvalidStateError,
    UserNotFoundError,
)

VALIDATION_ERROR_CODE = "VALIDATION_ERROR"
VALIDATION_ERROR_MESSAGE = "Um ou mais campos são inválidos."
USER_NOT_FOUND_CODE = "USER_NOT_FOUND"
USER_NOT_FOUND_MESSAGE = "Usuário não encontrado."
USER_INVALID_STATE_CODE = "USER_INVALID_STATE"
USER_INVALID_STATE_MESSAGE = "Esta ação não está disponível para a situação atual do usuário."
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

    async def on_not_found(request: Request, exc: UserNotFoundError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_404_NOT_FOUND,
            USER_NOT_FOUND_CODE,
            USER_NOT_FOUND_MESSAGE,
        )

    async def on_invalid_state(request: Request, exc: UserInvalidStateError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            USER_INVALID_STATE_CODE,
            USER_INVALID_STATE_MESSAGE,
        )

    async def on_invalid_catalog(request: Request, exc: InvalidCatalogError) -> JSONResponse:
        del request
        return error_response(
            status.HTTP_400_BAD_REQUEST,
            VALIDATION_ERROR_CODE,
            VALIDATION_ERROR_MESSAGE,
            {"field": exc.field},
        )

    async def on_unavailable(
        request: Request, exc: AuthorizationCacheUnavailableError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            SERVICE_UNAVAILABLE_CODE,
            SERVICE_UNAVAILABLE_MESSAGE,
        )

    app.add_exception_handler(RequestValidationError, on_request_validation)
    app.add_exception_handler(UserNotFoundError, on_not_found)
    app.add_exception_handler(UserInvalidStateError, on_invalid_state)
    app.add_exception_handler(InvalidCatalogError, on_invalid_catalog)
    app.add_exception_handler(AuthorizationCacheUnavailableError, on_unavailable)


def _first_field(errors: list[Any]) -> str | None:
    for error in errors:
        location = [part for part in error.get("loc", ()) if isinstance(part, str)]
        names = [part for part in location if part not in {"body", "query", "path", "header"}]
        if names:
            return names[-1]

    return None
