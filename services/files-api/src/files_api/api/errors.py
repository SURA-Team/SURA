"""Conversao dos erros do files-api em respostas HTTP no envelope padrao.

Codigos do catalogo do ADR-019; as mensagens nunca ecoam o valor recebido (ADR-011).
As mensagens de 400, 401 e 403 seguem os exemplos do contrato de Arquivos.
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sura_common.responses import build_error_response

from files_api.api.internal_auth import ServiceNotAllowedError
from files_api.application.errors import (
    FileContentNotReceivedError,
    FileInQuarantineError,
    FileUploadClosedError,
    InvalidFileInputError,
    PermissionDeniedError,
    StoredFileNotFoundError,
)
from files_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PasswordChangeRequiredError,
    PermissionResolutionUnavailableError,
)

VALIDATION_ERROR_CODE = "VALIDATION_ERROR"
VALIDATION_ERROR_MESSAGE = "Um ou mais campos são inválidos."
AUTH_ACCESS_TOKEN_FAILED_CODE = "AUTH_ACCESS_TOKEN_FAILED"
AUTH_ACCESS_TOKEN_FAILED_MESSAGE = "Sessão inválida ou expirada."
AUTH_PASSWORD_CHANGE_REQUIRED_CODE = "AUTH_PASSWORD_CHANGE_REQUIRED"
AUTH_PASSWORD_CHANGE_REQUIRED_MESSAGE = "Troque sua senha para continuar."
FORBIDDEN_CODE = "FORBIDDEN"
FORBIDDEN_MESSAGE = "Você não tem permissão para esta ação."
SERVICE_UNAVAILABLE_CODE = "SERVICE_UNAVAILABLE"
SERVICE_UNAVAILABLE_MESSAGE = "Serviço temporariamente indisponível. Tente novamente mais tarde."
FILE_NOT_FOUND_CODE = "FILE_NOT_FOUND"
FILE_NOT_FOUND_MESSAGE = "Arquivo não encontrado."
FILE_IN_QUARANTINE_CODE = "FILE_IN_QUARANTINE"
FILE_IN_QUARANTINE_MESSAGE = "O arquivo ainda está em verificação."
FILE_UPLOAD_CLOSED_CODE = "FILE_UPLOAD_CLOSED"
FILE_UPLOAD_CLOSED_MESSAGE = "O envio deste arquivo já foi encerrado."
FILE_CONTENT_NOT_RECEIVED_CODE = "FILE_CONTENT_NOT_RECEIVED"
FILE_CONTENT_NOT_RECEIVED_MESSAGE = "O conteúdo do arquivo ainda não foi recebido."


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

    async def on_service_not_allowed(request: Request, exc: ServiceNotAllowedError) -> JSONResponse:
        # O servico chamador nao esta em `x-sura-consumidor` da operacao (ADR-031).
        del request, exc
        return error_response(status.HTTP_403_FORBIDDEN, FORBIDDEN_CODE, FORBIDDEN_MESSAGE)

    async def on_permission_unavailable(request: Request, exc: Exception) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            SERVICE_UNAVAILABLE_CODE,
            SERVICE_UNAVAILABLE_MESSAGE,
        )

    async def on_file_not_found(request: Request, exc: StoredFileNotFoundError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_404_NOT_FOUND,
            FILE_NOT_FOUND_CODE,
            FILE_NOT_FOUND_MESSAGE,
        )

    async def on_file_in_quarantine(request: Request, exc: FileInQuarantineError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            FILE_IN_QUARANTINE_CODE,
            FILE_IN_QUARANTINE_MESSAGE,
        )

    async def on_invalid_file_input(request: Request, exc: InvalidFileInputError) -> JSONResponse:
        del request
        return error_response(
            status.HTTP_400_BAD_REQUEST,
            VALIDATION_ERROR_CODE,
            VALIDATION_ERROR_MESSAGE,
            {"field": exc.field},
        )

    async def on_upload_closed(request: Request, exc: FileUploadClosedError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            FILE_UPLOAD_CLOSED_CODE,
            FILE_UPLOAD_CLOSED_MESSAGE,
        )

    async def on_content_not_received(
        request: Request, exc: FileContentNotReceivedError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            FILE_CONTENT_NOT_RECEIVED_CODE,
            FILE_CONTENT_NOT_RECEIVED_MESSAGE,
        )

    app.add_exception_handler(RequestValidationError, on_request_validation)
    app.add_exception_handler(InvalidFileInputError, on_invalid_file_input)
    app.add_exception_handler(FileUploadClosedError, on_upload_closed)
    app.add_exception_handler(FileContentNotReceivedError, on_content_not_received)
    app.add_exception_handler(StoredFileNotFoundError, on_file_not_found)
    app.add_exception_handler(FileInQuarantineError, on_file_in_quarantine)
    app.add_exception_handler(ValidationError, on_validation)
    app.add_exception_handler(AccessTokenRejectedError, on_token_rejected)
    app.add_exception_handler(PasswordChangeRequiredError, on_password_change_required)
    app.add_exception_handler(PermissionDeniedError, on_forbidden)
    app.add_exception_handler(ServiceNotAllowedError, on_service_not_allowed)
    app.add_exception_handler(PermissionResolutionUnavailableError, on_permission_unavailable)


def _first_field(errors: list[Any]) -> str | None:
    for error in errors:
        location = [part for part in error.get("loc", ()) if isinstance(part, str)]
        names = [part for part in location if part not in {"body", "query", "path", "header"}]
        if names:
            return names[-1]

    return None
