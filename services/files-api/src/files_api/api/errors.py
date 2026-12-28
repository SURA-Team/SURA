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
    AccessGrantAlreadyExistsError,
    AccessSourceUnavailableError,
    EmergencyAccessAlreadyOpenError,
    EmergencyAccessNotFoundError,
    FileContentNotReceivedError,
    FileInQuarantineError,
    FileUploadClosedError,
    FolderAccessDeniedError,
    FolderNameAlreadyExistsError,
    FolderNotEmptyError,
    FolderNotFoundError,
    InvalidFileInputError,
    PermissionDeniedError,
    StoredFileNotFoundError,
)
from files_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PasswordChangeRequiredError,
    PermissionResolutionUnavailableError,
)
from files_api.application.ports.user_access_directory import DirectoryUnavailableError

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
# Pastas e acesso (SPEC-002), com as mensagens dos exemplos do contrato de Arquivos.
FOLDER_NOT_FOUND_CODE = "FOLDER_NOT_FOUND"
FOLDER_NOT_FOUND_MESSAGE = "Pasta não encontrada."
FOLDER_ACCESS_DENIED_CODE = "FOLDER_ACCESS_DENIED"
FOLDER_ACCESS_DENIED_MESSAGE = "Você não tem acesso a esta pasta."
FOLDER_NAME_ALREADY_EXISTS_CODE = "FOLDER_NAME_ALREADY_EXISTS"
FOLDER_NAME_ALREADY_EXISTS_MESSAGE = "Já existe uma pasta com esse nome aqui."
FOLDER_NOT_EMPTY_CODE = "FOLDER_NOT_EMPTY"
FOLDER_NOT_EMPTY_MESSAGE = "Esvazie a pasta antes de excluí-la."
ACCESS_GRANT_ALREADY_EXISTS_CODE = "ACCESS_GRANT_ALREADY_EXISTS"
ACCESS_GRANT_ALREADY_EXISTS_MESSAGE = "Esse acesso já foi concedido."
EMERGENCY_ACCESS_ALREADY_OPEN_CODE = "EMERGENCY_ACCESS_ALREADY_OPEN"
EMERGENCY_ACCESS_ALREADY_OPEN_MESSAGE = "Você já tem um acesso de emergência aberto nesta pasta."
EMERGENCY_ACCESS_NOT_FOUND_CODE = "EMERGENCY_ACCESS_NOT_FOUND"
EMERGENCY_ACCESS_NOT_FOUND_MESSAGE = "Acesso de emergência não encontrado."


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

    async def on_folder_not_found(request: Request, exc: FolderNotFoundError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_404_NOT_FOUND, FOLDER_NOT_FOUND_CODE, FOLDER_NOT_FOUND_MESSAGE
        )

    async def on_folder_access_denied(
        request: Request, exc: FolderAccessDeniedError
    ) -> JSONResponse:
        # Sem `requiredPermission`: nao ha permissao do catalogo a informar (ADR-019).
        del request
        return error_response(
            status.HTTP_403_FORBIDDEN,
            FOLDER_ACCESS_DENIED_CODE,
            FOLDER_ACCESS_DENIED_MESSAGE,
            {"reason": exc.reason},
        )

    async def on_folder_name_exists(
        request: Request, exc: FolderNameAlreadyExistsError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            FOLDER_NAME_ALREADY_EXISTS_CODE,
            FOLDER_NAME_ALREADY_EXISTS_MESSAGE,
            {"field": "name"},
        )

    async def on_folder_not_empty(request: Request, exc: FolderNotEmptyError) -> JSONResponse:
        del request
        return error_response(
            status.HTTP_409_CONFLICT,
            FOLDER_NOT_EMPTY_CODE,
            FOLDER_NOT_EMPTY_MESSAGE,
            {"hasFiles": exc.has_files, "hasSubfolders": exc.has_subfolders},
        )

    async def on_grant_exists(
        request: Request, exc: AccessGrantAlreadyExistsError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            ACCESS_GRANT_ALREADY_EXISTS_CODE,
            ACCESS_GRANT_ALREADY_EXISTS_MESSAGE,
        )

    async def on_emergency_open(
        request: Request, exc: EmergencyAccessAlreadyOpenError
    ) -> JSONResponse:
        del request
        return error_response(
            status.HTTP_409_CONFLICT,
            EMERGENCY_ACCESS_ALREADY_OPEN_CODE,
            EMERGENCY_ACCESS_ALREADY_OPEN_MESSAGE,
            {"emergencyAccessId": exc.emergency_id},
        )

    async def on_emergency_not_found(
        request: Request, exc: EmergencyAccessNotFoundError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_404_NOT_FOUND,
            EMERGENCY_ACCESS_NOT_FOUND_CODE,
            EMERGENCY_ACCESS_NOT_FOUND_MESSAGE,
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
    # Usuarios ou Estrutura fora, quando a decisao dependia deles (ADR-007; SPEC-002).
    app.add_exception_handler(AccessSourceUnavailableError, on_permission_unavailable)
    app.add_exception_handler(DirectoryUnavailableError, on_permission_unavailable)
    app.add_exception_handler(FolderNotFoundError, on_folder_not_found)
    app.add_exception_handler(FolderAccessDeniedError, on_folder_access_denied)
    app.add_exception_handler(FolderNameAlreadyExistsError, on_folder_name_exists)
    app.add_exception_handler(FolderNotEmptyError, on_folder_not_empty)
    app.add_exception_handler(AccessGrantAlreadyExistsError, on_grant_exists)
    app.add_exception_handler(EmergencyAccessAlreadyOpenError, on_emergency_open)
    app.add_exception_handler(EmergencyAccessNotFoundError, on_emergency_not_found)


def _first_field(errors: list[Any]) -> str | None:
    for error in errors:
        location = [part for part in error.get("loc", ()) if isinstance(part, str)]
        names = [part for part in location if part not in {"body", "query", "path", "header"}]
        if names:
            return names[-1]

    return None
