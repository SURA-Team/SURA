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

from users_api.application.errors import UserNotFoundError

VALIDATION_ERROR_CODE = "VALIDATION_ERROR"
VALIDATION_ERROR_MESSAGE = "Um ou mais campos são inválidos."
USER_NOT_FOUND_CODE = "USER_NOT_FOUND"
USER_NOT_FOUND_MESSAGE = "Usuário não encontrado."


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

    app.add_exception_handler(RequestValidationError, on_request_validation)
    app.add_exception_handler(ValidationError, on_validation)
    app.add_exception_handler(UserNotFoundError, on_not_found)


def _first_field(errors: list[Any]) -> str | None:
    for error in errors:
        location = [part for part in error.get("loc", ()) if isinstance(part, str)]
        names = [part for part in location if part not in {"body", "query", "path", "header"}]
        if names:
            return names[-1]

    return None
