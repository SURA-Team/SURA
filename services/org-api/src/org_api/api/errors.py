"""Conversao dos erros do org-api em respostas HTTP no envelope padrao.

Os codigos seguem o catalogo do ADR-019 e o `SERVICE_UNAVAILABLE` do ADR-025. As
mensagens sao seguras: nunca ecoam o valor recebido nem detalhes tecnicos (ADR-011).
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sura_common.responses import build_error_response

from org_api.application.errors import (
    DependencyUnavailableError,
    InvalidStatusChangeError,
    PermissionDeniedError,
    PropertyAlreadyExistsError,
    PropertyHasLinkedUsersError,
    PropertyNotFoundError,
    SectorAlreadyExistsError,
    UnknownJobTitlesError,
)
from org_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PermissionResolutionUnavailableError,
)
from org_api.domain.property import PropertyAlreadyInactiveError

VALIDATION_ERROR_CODE = "VALIDATION_ERROR"
VALIDATION_ERROR_MESSAGE = "Um ou mais campos são inválidos."
AUTH_ACCESS_TOKEN_FAILED_CODE = "AUTH_ACCESS_TOKEN_FAILED"
AUTH_ACCESS_TOKEN_FAILED_MESSAGE = "Não foi possível autenticar com o token informado."
FORBIDDEN_CODE = "FORBIDDEN"
FORBIDDEN_MESSAGE = "Você não tem permissão para esta ação."
PROPERTY_NOT_FOUND_CODE = "PROPERTY_NOT_FOUND"
PROPERTY_NOT_FOUND_MESSAGE = "Propriedade não encontrada."
PROPERTY_ALREADY_EXISTS_CODE = "PROPERTY_ALREADY_EXISTS"
PROPERTY_ALREADY_EXISTS_MESSAGE = "Já existe uma propriedade cadastrada com este CNPJ."
PROPERTY_ALREADY_INACTIVE_CODE = "PROPERTY_ALREADY_INACTIVE"
PROPERTY_ALREADY_INACTIVE_MESSAGE = "A propriedade já está inativa."
PROPERTY_HAS_LINKED_USERS_CODE = "PROPERTY_HAS_LINKED_USERS"
PROPERTY_HAS_LINKED_USERS_MESSAGE = "A propriedade possui colaboradores vinculados."
SECTOR_ALREADY_EXISTS_CODE = "SECTOR_ALREADY_EXISTS"
SECTOR_ALREADY_EXISTS_MESSAGE = "Já existe um setor cadastrado com este nome."
SERVICE_UNAVAILABLE_CODE = "SERVICE_UNAVAILABLE"
SERVICE_UNAVAILABLE_MESSAGE = "Serviço temporariamente indisponível. Tente novamente mais tarde."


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

    async def on_invalid_status(request: Request, exc: InvalidStatusChangeError) -> JSONResponse:
        del request, exc
        return validation_error_response([{"loc": ("body", "status")}])

    async def on_token_rejected(request: Request, exc: AccessTokenRejectedError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_401_UNAUTHORIZED,
            AUTH_ACCESS_TOKEN_FAILED_CODE,
            AUTH_ACCESS_TOKEN_FAILED_MESSAGE,
        )

    async def on_forbidden(request: Request, exc: PermissionDeniedError) -> JSONResponse:
        del request
        return error_response(
            status.HTTP_403_FORBIDDEN,
            FORBIDDEN_CODE,
            FORBIDDEN_MESSAGE,
            {"requiredPermission": exc.required_permission},
        )

    async def on_not_found(request: Request, exc: PropertyNotFoundError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_404_NOT_FOUND,
            PROPERTY_NOT_FOUND_CODE,
            PROPERTY_NOT_FOUND_MESSAGE,
        )

    async def on_already_exists(request: Request, exc: PropertyAlreadyExistsError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            PROPERTY_ALREADY_EXISTS_CODE,
            PROPERTY_ALREADY_EXISTS_MESSAGE,
        )

    async def on_already_inactive(
        request: Request,
        exc: PropertyAlreadyInactiveError,
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            PROPERTY_ALREADY_INACTIVE_CODE,
            PROPERTY_ALREADY_INACTIVE_MESSAGE,
        )

    async def on_linked_users(request: Request, exc: PropertyHasLinkedUsersError) -> JSONResponse:
        del request
        return error_response(
            status.HTTP_409_CONFLICT,
            PROPERTY_HAS_LINKED_USERS_CODE,
            PROPERTY_HAS_LINKED_USERS_MESSAGE,
            {"linkedUsersCount": exc.linked_users_count},
        )

    async def on_sector_already_exists(
        request: Request,
        exc: SectorAlreadyExistsError,
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            SECTOR_ALREADY_EXISTS_CODE,
            SECTOR_ALREADY_EXISTS_MESSAGE,
        )

    async def on_unknown_job_titles(
        request: Request,
        exc: UnknownJobTitlesError,
    ) -> JSONResponse:
        del request, exc
        return validation_error_response([{"loc": ("body", "jobTitleIds")}])

    async def on_unavailable(request: Request, exc: Exception) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            SERVICE_UNAVAILABLE_CODE,
            SERVICE_UNAVAILABLE_MESSAGE,
        )

    app.add_exception_handler(RequestValidationError, on_request_validation)
    app.add_exception_handler(ValidationError, on_validation)
    app.add_exception_handler(InvalidStatusChangeError, on_invalid_status)
    app.add_exception_handler(AccessTokenRejectedError, on_token_rejected)
    app.add_exception_handler(PermissionDeniedError, on_forbidden)
    app.add_exception_handler(PropertyNotFoundError, on_not_found)
    app.add_exception_handler(PropertyAlreadyExistsError, on_already_exists)
    app.add_exception_handler(PropertyAlreadyInactiveError, on_already_inactive)
    app.add_exception_handler(PropertyHasLinkedUsersError, on_linked_users)
    app.add_exception_handler(SectorAlreadyExistsError, on_sector_already_exists)
    app.add_exception_handler(UnknownJobTitlesError, on_unknown_job_titles)
    app.add_exception_handler(DependencyUnavailableError, on_unavailable)
    app.add_exception_handler(PermissionResolutionUnavailableError, on_unavailable)


def _first_field(errors: list[Any]) -> str | None:
    for error in errors:
        location = [part for part in error.get("loc", ()) if isinstance(part, str)]
        names = [part for part in location if part not in {"body", "query", "path", "header"}]
        if names:
            return names[-1]

    return None
