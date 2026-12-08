"""Conversao dos erros do tasks-api em respostas HTTP no envelope `{ success, error }`.

Por enquanto a validacao (ADR-011), a indisponibilidade de dependencia e as rotas
inexistentes; os erros de negocio da SPEC-035 entram com T018. As mensagens nunca ecoam
o valor recebido (ADR-011).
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

from tasks_api.application.errors import DependencyUnavailableError

VALIDATION_ERROR_CODE = "VALIDATION_ERROR"
VALIDATION_ERROR_MESSAGE = "Um ou mais campos são inválidos."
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
    app.add_exception_handler(DependencyUnavailableError, on_unavailable)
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
