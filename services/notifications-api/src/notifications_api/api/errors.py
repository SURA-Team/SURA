"""Conversao dos erros do notifications-api em respostas HTTP no envelope `{ success, error }`.

Codigos e mensagens do contrato de Notificacoes e do catalogo do ADR-019. A validacao
responde HTTP 400 `VALIDATION_ERROR` com o caminho do campo em `details.field`, sem
devolver o valor recebido (ADR-011).
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy.exc import OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException
from sura_common.responses import build_error_response

from notifications_api.api.internal_auth import ServiceNotAllowedError
from notifications_api.application.errors import (
    DependencyUnavailableError,
    InvalidFieldError,
)
from notifications_api.application.ports.identity import (
    AccessTokenRejectedError,
    IdentityUnavailableError,
    PasswordChangeRequiredError,
)

VALIDATION_ERROR_CODE = "VALIDATION_ERROR"
VALIDATION_ERROR_MESSAGE = "Um ou mais campos são inválidos."
AUTH_ACCESS_TOKEN_FAILED_CODE = "AUTH_ACCESS_TOKEN_FAILED"
AUTH_ACCESS_TOKEN_FAILED_MESSAGE = "Sessão inválida ou expirada."
AUTH_PASSWORD_CHANGE_REQUIRED_CODE = "AUTH_PASSWORD_CHANGE_REQUIRED"
AUTH_PASSWORD_CHANGE_REQUIRED_MESSAGE = "Troque a senha temporária para continuar."
FORBIDDEN_CODE = "FORBIDDEN"
FORBIDDEN_MESSAGE = "Você não tem permissão para realizar esta ação."
SERVICE_UNAVAILABLE_CODE = "SERVICE_UNAVAILABLE"
SERVICE_UNAVAILABLE_MESSAGE = "Serviço temporariamente indisponível."
NOT_FOUND_CODE = "NOT_FOUND"
NOT_FOUND_MESSAGE = "Recurso não encontrado."
METHOD_NOT_ALLOWED_CODE = "METHOD_NOT_ALLOWED"
METHOD_NOT_ALLOWED_MESSAGE = "Método não permitido."

REASON_REQUIRED = "required"
REASON_INVALID_FORMAT = "invalid_format"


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
    `invalid_format` para o valor fora do formato. O campo desconhecido vai sem motivo.
    """

    if not errors:
        return field_error_response(None)
    first = errors[0]
    return field_error_response(field_path(first.get("loc", ())), _reason(first.get("type")))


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

    async def on_invalid_field(request: Request, exc: InvalidFieldError) -> JSONResponse:
        del request
        return field_error_response(exc.field, exc.reason)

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
        # Unica recusa 403 das operacoes publicas, que nao exigem permissao (ADR-026).
        del request, exc
        return error_response(
            status.HTTP_403_FORBIDDEN,
            AUTH_PASSWORD_CHANGE_REQUIRED_CODE,
            AUTH_PASSWORD_CHANGE_REQUIRED_MESSAGE,
        )

    async def on_service_not_allowed(
        request: Request, exc: ServiceNotAllowedError
    ) -> JSONResponse:
        # Sem `details.requiredPermission`: e o servico que nao consome a operacao (ADR-031).
        del request, exc
        return error_response(status.HTTP_403_FORBIDDEN, FORBIDDEN_CODE, FORBIDDEN_MESSAGE)

    async def on_unavailable(request: Request, exc: Exception) -> JSONResponse:
        # Identidade nao conferida, dependencia fora ou banco sem resposta (ADR-007).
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
    app.add_exception_handler(AccessTokenRejectedError, on_token_rejected)
    app.add_exception_handler(PasswordChangeRequiredError, on_password_change_required)
    app.add_exception_handler(ServiceNotAllowedError, on_service_not_allowed)
    app.add_exception_handler(IdentityUnavailableError, on_unavailable)
    app.add_exception_handler(DependencyUnavailableError, on_unavailable)
    app.add_exception_handler(OperationalError, on_unavailable)
    app.add_exception_handler(StarletteHTTPException, on_http_exception)


_LOCATION_PREFIXES = {"body", "query", "path", "header"}

# Tipos de erro do Pydantic que nao viram motivo: o campo desconhecido e o JSON invalido.
_TYPES_WITHOUT_REASON = {"extra_forbidden", "json_invalid"}


def field_path(location: Any) -> str | None:
    """Caminho do campo no corpo ou na consulta, como `events[1].params.reason`.

    So o primeiro elemento indica de onde o campo veio; um campo pode se chamar `query` ou
    `body`. Sem nenhum nome (o corpo inteiro), nao ha campo.
    """

    parts = list(location)
    if parts and parts[0] in _LOCATION_PREFIXES:
        parts = parts[1:]

    path = ""
    for part in parts:
        if isinstance(part, int):
            path += f"[{part}]"
        elif isinstance(part, str):
            path = f"{path}.{part}" if path else part
    return path or None


def _reason(error_type: str | None) -> str | None:
    if error_type is None or error_type in _TYPES_WITHOUT_REASON:
        return None
    if error_type == "missing":
        return REASON_REQUIRED
    return REASON_INVALID_FORMAT
