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
    AddressLookupRateLimitedError,
    AddressNotFoundError,
    AdminMinimumError,
    AuthorizationCacheUnavailableError,
    DownloadEmailUnavailableError,
    InvalidFieldError,
    InvitationConflictError,
    PermissionDeniedError,
    RoleIsProtectedError,
    SessionRevocationUnavailableError,
    TemporaryPasswordRevocationUnavailableError,
    TemporaryPasswordUnavailableError,
    UserAlreadyInactiveError,
    UserInvalidStateError,
    UserNotFoundError,
)
from users_api.application.ports.address_lookup import LookupRateLimiterUnavailableError
from users_api.application.ports.invitation import (
    StructureReadDeniedError,
    StructureUnavailableError,
)
from users_api.application.ports.job_title_roles import (
    JobTitleDirectoryUnavailableError,
)
from users_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PasswordChangeRequiredError,
    PermissionResolutionUnavailableError,
)

VALIDATION_ERROR_CODE = "VALIDATION_ERROR"
VALIDATION_ERROR_MESSAGE = "Um ou mais campos são inválidos."
USER_NOT_FOUND_CODE = "USER_NOT_FOUND"
USER_NOT_FOUND_MESSAGE = "Usuário não encontrado."
USER_INVALID_STATE_CODE = "USER_INVALID_STATE"
USER_INVALID_STATE_MESSAGE = "Esta ação não está disponível para a situação atual do usuário."
USER_ALREADY_INACTIVE_CODE = "USER_ALREADY_INACTIVE"
USER_ALREADY_INACTIVE_MESSAGE = "O usuário já está inativo."
USER_ADMIN_MINIMUM_CODE = "USER_ADMIN_MINIMUM"
USER_ADMIN_MINIMUM_MESSAGE = "O sistema precisa manter ao menos dois administradores ativos."
ROLE_IS_PROTECTED_CODE = "ROLE_IS_PROTECTED"
ROLE_IS_PROTECTED_MESSAGE = "O perfil admin não pode ser vinculado a cargo."
AUTH_ACCESS_TOKEN_FAILED_CODE = "AUTH_ACCESS_TOKEN_FAILED"
AUTH_ACCESS_TOKEN_FAILED_MESSAGE = "Sessão inválida ou expirada."
AUTH_PASSWORD_CHANGE_REQUIRED_CODE = "AUTH_PASSWORD_CHANGE_REQUIRED"
AUTH_PASSWORD_CHANGE_REQUIRED_MESSAGE = "Troque sua senha para continuar."
FORBIDDEN_CODE = "FORBIDDEN"
FORBIDDEN_MESSAGE = "Você não tem permissão para realizar esta ação."
SERVICE_UNAVAILABLE_CODE = "SERVICE_UNAVAILABLE"
SERVICE_UNAVAILABLE_MESSAGE = "Serviço temporariamente indisponível. Tente novamente."
# Consulta de CEP (TASK-USER-016). O limite usa os codigos da classe "Limite de
# requisicoes" do catalogo das convencoes dos contratos (ADR-009 e ADR-019).
ADDRESS_NOT_FOUND_CODE = "ADDRESS_NOT_FOUND"
ADDRESS_NOT_FOUND_MESSAGE = "Não encontramos o endereço deste CEP. Preencha os dados manualmente."
RATE_LIMIT_EXCEEDED_CODE = "AUTH_RATE_LIMIT_EXCEEDED"
RATE_LIMIT_EXCEEDED_MESSAGE = "Muitas tentativas. Tente novamente mais tarde."
RATE_LIMIT_UNAVAILABLE_CODE = "AUTH_RATE_LIMIT_UNAVAILABLE"
RATE_LIMIT_UNAVAILABLE_MESSAGE = "Serviço temporariamente indisponível."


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

    async def on_already_inactive(request: Request, exc: UserAlreadyInactiveError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            USER_ALREADY_INACTIVE_CODE,
            USER_ALREADY_INACTIVE_MESSAGE,
        )

    async def on_admin_minimum(request: Request, exc: AdminMinimumError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            USER_ADMIN_MINIMUM_CODE,
            USER_ADMIN_MINIMUM_MESSAGE,
        )

    async def on_role_is_protected(request: Request, exc: RoleIsProtectedError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            ROLE_IS_PROTECTED_CODE,
            ROLE_IS_PROTECTED_MESSAGE,
        )

    # Tambem trata InvalidCatalogError, que herda de InvalidFieldError.
    async def on_invalid_field(request: Request, exc: InvalidFieldError) -> JSONResponse:
        del request
        return error_response(
            status.HTTP_400_BAD_REQUEST,
            VALIDATION_ERROR_CODE,
            VALIDATION_ERROR_MESSAGE,
            {"field": exc.field},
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

    async def on_structure_read_denied(
        request: Request, exc: StructureReadDeniedError
    ) -> JSONResponse:
        """Estrutura recusou quem chama: falta-lhe a permissao de leitura dela (ADR-019)."""

        del request
        return error_response(
            status.HTTP_403_FORBIDDEN,
            FORBIDDEN_CODE,
            FORBIDDEN_MESSAGE,
            {"requiredPermission": exc.required_permission},
        )

    async def on_invitation_conflict(
        request: Request, exc: InvitationConflictError
    ) -> JSONResponse:
        """`InvitationConflict`: um codigo para cada caso (RN-AUTH-02, ADR-030)."""

        del request
        return error_response(status.HTTP_409_CONFLICT, exc.code, exc.message)

    # Fail closed: sem a Auth API (permissao), sem a confirmacao da invalidacao do cache ou
    # sem a confirmacao da revogacao, a operacao nao e concluida (ADR-007, ADR-025, ADR-030).
    async def on_service_unavailable(
        request: Request,
        exc: AuthorizationCacheUnavailableError
        | PermissionResolutionUnavailableError
        | SessionRevocationUnavailableError
        | JobTitleDirectoryUnavailableError
        | StructureUnavailableError
        | TemporaryPasswordUnavailableError
        | TemporaryPasswordRevocationUnavailableError
        | DownloadEmailUnavailableError,
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            SERVICE_UNAVAILABLE_CODE,
            SERVICE_UNAVAILABLE_MESSAGE,
        )

    async def on_address_not_found(request: Request, exc: AddressNotFoundError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_404_NOT_FOUND,
            ADDRESS_NOT_FOUND_CODE,
            ADDRESS_NOT_FOUND_MESSAGE,
        )

    async def on_rate_limited(
        request: Request, exc: AddressLookupRateLimitedError
    ) -> JSONResponse:
        del request
        response = error_response(
            status.HTTP_429_TOO_MANY_REQUESTS,
            RATE_LIMIT_EXCEEDED_CODE,
            RATE_LIMIT_EXCEEDED_MESSAGE,
        )
        response.headers["Retry-After"] = str(max(1, exc.retry_after_seconds))
        return response

    async def on_rate_limiter_unavailable(
        request: Request, exc: LookupRateLimiterUnavailableError
    ) -> JSONResponse:
        """Limitador fora do ar impede a consulta (fail closed, ADR-009)."""

        del request, exc
        return error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            RATE_LIMIT_UNAVAILABLE_CODE,
            RATE_LIMIT_UNAVAILABLE_MESSAGE,
        )

    app.add_exception_handler(RequestValidationError, on_request_validation)
    app.add_exception_handler(AddressNotFoundError, on_address_not_found)
    app.add_exception_handler(AddressLookupRateLimitedError, on_rate_limited)
    app.add_exception_handler(LookupRateLimiterUnavailableError, on_rate_limiter_unavailable)
    app.add_exception_handler(UserNotFoundError, on_not_found)
    app.add_exception_handler(UserInvalidStateError, on_invalid_state)
    app.add_exception_handler(InvalidFieldError, on_invalid_field)
    app.add_exception_handler(AuthorizationCacheUnavailableError, on_service_unavailable)
    app.add_exception_handler(AccessTokenRejectedError, on_token_rejected)
    app.add_exception_handler(PasswordChangeRequiredError, on_password_change_required)
    app.add_exception_handler(PermissionDeniedError, on_forbidden)
    app.add_exception_handler(PermissionResolutionUnavailableError, on_service_unavailable)
    app.add_exception_handler(UserAlreadyInactiveError, on_already_inactive)
    app.add_exception_handler(AdminMinimumError, on_admin_minimum)
    app.add_exception_handler(SessionRevocationUnavailableError, on_service_unavailable)
    app.add_exception_handler(RoleIsProtectedError, on_role_is_protected)
    app.add_exception_handler(JobTitleDirectoryUnavailableError, on_service_unavailable)
    app.add_exception_handler(InvitationConflictError, on_invitation_conflict)
    app.add_exception_handler(StructureReadDeniedError, on_structure_read_denied)
    app.add_exception_handler(StructureUnavailableError, on_service_unavailable)
    app.add_exception_handler(TemporaryPasswordUnavailableError, on_service_unavailable)
    app.add_exception_handler(TemporaryPasswordRevocationUnavailableError, on_service_unavailable)
    app.add_exception_handler(DownloadEmailUnavailableError, on_service_unavailable)


def _first_field(errors: list[Any]) -> str | None:
    for error in errors:
        location = [part for part in error.get("loc", ()) if isinstance(part, str)]
        names = [part for part in location if part not in {"body", "query", "path", "header"}]
        if names:
            return names[-1]

    return None
