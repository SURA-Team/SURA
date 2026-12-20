"""Conversao dos erros do users-api em respostas HTTP no envelope padrao.

Codigos do catalogo do ADR-019; as mensagens nunca ecoam o valor recebido (ADR-011).
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sura_common.formats import REASONS as FORMAT_REASONS
from sura_common.responses import build_error_response

from users_api.api.access_audit import record_access_denied
from users_api.api.internal_auth import ServiceNotAllowedError
from users_api.application.errors import (
    AddressNotFoundError,
    AdminMinimumError,
    AuthorizationCacheUnavailableError,
    IdempotencyKeyReusedError,
    InvalidFieldError,
    InvitationChangedDuringCancellationError,
    InvitationConflictError,
    OperationKeyConflictError,
    PermissionDeniedError,
    ReactivationSupersededError,
    RoleAlreadyExistsError,
    RoleInUseError,
    RoleIsProtectedError,
    RoleNotFoundError,
    SessionRevocationUnavailableError,
    TemporaryPasswordRevocationUnavailableError,
    TemporaryPasswordUnavailableError,
    UserAlreadyInactiveError,
    UserInvalidStateError,
    UserNotFoundError,
    UserWithoutRolesError,
)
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
from users_api.application.ports.property_managers import (
    LastPropertyManagerError,
    PrimaryPropertyManagerError,
    PropertyManagersUnavailableError,
)
from users_api.domain.audit import AuditAction
from users_api.domain.property_managers import PrimaryManagerBlock, RemainingManager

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
ROLE_NOT_FOUND_CODE = "ROLE_NOT_FOUND"
ROLE_NOT_FOUND_MESSAGE = "Perfil não encontrado."
ROLE_ALREADY_EXISTS_CODE = "ROLE_ALREADY_EXISTS"
ROLE_ALREADY_EXISTS_MESSAGE = "Já existe um perfil com este código."
ROLE_IN_USE_CODE = "ROLE_IN_USE"
ROLE_IN_USE_MESSAGE = "O perfil está em uso e não pode ser excluído."
USER_WITHOUT_ROLES_CODE = "USER_WITHOUT_ROLES"
USER_WITHOUT_ROLES_MESSAGE = "O usuário precisa ter ao menos um perfil."
AUTH_ACCESS_TOKEN_FAILED_CODE = "AUTH_ACCESS_TOKEN_FAILED"
AUTH_ACCESS_TOKEN_FAILED_MESSAGE = "Sessão inválida ou expirada."
AUTH_PASSWORD_CHANGE_REQUIRED_CODE = "AUTH_PASSWORD_CHANGE_REQUIRED"
AUTH_PASSWORD_CHANGE_REQUIRED_MESSAGE = "Troque sua senha para continuar."
FORBIDDEN_CODE = "FORBIDDEN"
FORBIDDEN_MESSAGE = "Você não tem permissão para realizar esta ação."
SERVICE_UNAVAILABLE_CODE = "SERVICE_UNAVAILABLE"
SERVICE_UNAVAILABLE_MESSAGE = "Serviço temporariamente indisponível. Tente novamente."
# Reativacao com a mesma chave e outro vinculo (SPEC-016, ADR-056).
IDEMPOTENCY_KEY_REUSED_CODE = "IDEMPOTENCY_KEY_REUSED"
IDEMPOTENCY_KEY_REUSED_MESSAGE = "Esta solicitação já foi feita com outros dados."
# Cancelamento em lote dos convites (SPEC-010, D5).
IDEMPOTENCY_KEY_CONFLICT_CODE = "IDEMPOTENCY_KEY_CONFLICT"
IDEMPOTENCY_KEY_CONFLICT_MESSAGE = "A chave da operação já foi usada com outro conteúdo."
# Consulta de CEP (TASK-USER-016, ADR-027).
ADDRESS_NOT_FOUND_CODE = "ADDRESS_NOT_FOUND"
ADDRESS_NOT_FOUND_MESSAGE = "Não encontramos o endereço deste CEP. Preencha os dados manualmente."
# Responsaveis de propriedade na transferencia e na inativacao (SPEC-013, pesquisa D9).
USER_IS_LAST_PROPERTY_MANAGER_CODE = "USER_IS_LAST_PROPERTY_MANAGER"
USER_IS_LAST_PROPERTY_MANAGER_MESSAGE = "O usuário é o último responsável de uma propriedade."
USER_IS_PRIMARY_PROPERTY_MANAGER_CODE = "USER_IS_PRIMARY_PROPERTY_MANAGER"
USER_IS_PRIMARY_PROPERTY_MANAGER_MESSAGE = "O usuário é o responsável principal de uma propriedade."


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
    """HTTP 400 `VALIDATION_ERROR`, informando o campo recusado sem o valor.

    Nos campos da SPEC-021 (CEP e telefone), `details.reason` traz o motivo da recusa
    (pesquisa D6 da spec; ADR-011).
    """

    return error_response(
        status.HTTP_400_BAD_REQUEST,
        VALIDATION_ERROR_CODE,
        VALIDATION_ERROR_MESSAGE,
        _first_field_details(errors) or None,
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
        """A mensagem depende da operacao recusada (vincular a cargo ou editar permissoes)."""

        del request
        return error_response(status.HTTP_409_CONFLICT, ROLE_IS_PROTECTED_CODE, exc.message)

    async def on_role_not_found(request: Request, exc: RoleNotFoundError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_404_NOT_FOUND,
            ROLE_NOT_FOUND_CODE,
            ROLE_NOT_FOUND_MESSAGE,
        )

    async def on_role_already_exists(
        request: Request, exc: RoleAlreadyExistsError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            ROLE_ALREADY_EXISTS_CODE,
            ROLE_ALREADY_EXISTS_MESSAGE,
        )

    async def on_role_in_use(request: Request, exc: RoleInUseError) -> JSONResponse:
        del request
        return error_response(
            status.HTTP_409_CONFLICT,
            ROLE_IN_USE_CODE,
            ROLE_IN_USE_MESSAGE,
            {"jobTitlesCount": exc.job_titles_count, "usersCount": exc.users_count},
        )

    async def on_user_without_roles(
        request: Request, exc: UserWithoutRolesError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            USER_WITHOUT_ROLES_CODE,
            USER_WITHOUT_ROLES_MESSAGE,
        )

    # Tambem trata InvalidCatalogError, que herda de InvalidFieldError.
    async def on_invalid_field(request: Request, exc: InvalidFieldError) -> JSONResponse:
        del request
        details = {"field": exc.field}
        if exc.reason is not None:
            details["reason"] = exc.reason
        if exc.fields:
            details["fields"] = list(exc.fields)
        return error_response(
            status.HTTP_400_BAD_REQUEST,
            VALIDATION_ERROR_CODE,
            VALIDATION_ERROR_MESSAGE,
            details,
        )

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

    async def on_service_not_allowed(request: Request, exc: ServiceNotAllowedError) -> JSONResponse:
        # O servico chamador nao esta em `x-sura-consumidor` da operacao (ADR-031).
        del request, exc
        return error_response(status.HTTP_403_FORBIDDEN, FORBIDDEN_CODE, FORBIDDEN_MESSAGE)

    async def on_structure_read_denied(
        request: Request, exc: StructureReadDeniedError
    ) -> JSONResponse:
        """Estrutura recusou quem chama: falta-lhe a permissao de leitura dela (ADR-019)."""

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

    async def on_invitation_conflict(
        request: Request, exc: InvitationConflictError
    ) -> JSONResponse:
        """`InvitationConflict`: um codigo para cada caso (RN-AUTH-02, ADR-030)."""

        del request
        return error_response(status.HTTP_409_CONFLICT, exc.code, exc.message)

    async def on_idempotency_key_reused(
        request: Request, exc: IdempotencyKeyReusedError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            IDEMPOTENCY_KEY_REUSED_CODE,
            IDEMPOTENCY_KEY_REUSED_MESSAGE,
        )

    async def on_operation_key_conflict(
        request: Request, exc: OperationKeyConflictError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            IDEMPOTENCY_KEY_CONFLICT_CODE,
            IDEMPOTENCY_KEY_CONFLICT_MESSAGE,
        )

    # Fail closed: sem a Auth API (permissao), sem a confirmacao da invalidacao do cache ou
    # sem a confirmacao da revogacao, a operacao nao e concluida (ADR-007, ADR-025, ADR-030).
    async def on_service_unavailable(
        request: Request,
        exc: AuthorizationCacheUnavailableError
        | PermissionResolutionUnavailableError
        | SessionRevocationUnavailableError
        | JobTitleDirectoryUnavailableError
        | StructureUnavailableError
        | InvitationChangedDuringCancellationError
        | TemporaryPasswordUnavailableError
        | TemporaryPasswordRevocationUnavailableError
        | PropertyManagersUnavailableError
        | ReactivationSupersededError,
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            SERVICE_UNAVAILABLE_CODE,
            SERVICE_UNAVAILABLE_MESSAGE,
        )

    async def on_last_property_manager(
        request: Request, exc: LastPropertyManagerError
    ) -> JSONResponse:
        """`RN-ORG-39` e `RN-USER-85`: as propriedades que ficariam sem responsavel."""

        del request
        return error_response(
            status.HTTP_409_CONFLICT,
            USER_IS_LAST_PROPERTY_MANAGER_CODE,
            USER_IS_LAST_PROPERTY_MANAGER_MESSAGE,
            _last_manager_details(exc),
        )

    async def on_primary_property_manager(
        request: Request, exc: PrimaryPropertyManagerError
    ) -> JSONResponse:
        """`RN-ORG-38`: por propriedade, os responsaveis que ficam, com o nome (D9)."""

        del request
        return error_response(
            status.HTTP_409_CONFLICT,
            USER_IS_PRIMARY_PROPERTY_MANAGER_CODE,
            USER_IS_PRIMARY_PROPERTY_MANAGER_MESSAGE,
            {"properties": [_present_block(block) for block in exc.properties]},
        )

    async def on_address_not_found(request: Request, exc: AddressNotFoundError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_404_NOT_FOUND,
            ADDRESS_NOT_FOUND_CODE,
            ADDRESS_NOT_FOUND_MESSAGE,
        )

    app.add_exception_handler(RequestValidationError, on_request_validation)
    app.add_exception_handler(AddressNotFoundError, on_address_not_found)
    app.add_exception_handler(UserNotFoundError, on_not_found)
    app.add_exception_handler(UserInvalidStateError, on_invalid_state)
    app.add_exception_handler(InvalidFieldError, on_invalid_field)
    app.add_exception_handler(AuthorizationCacheUnavailableError, on_service_unavailable)
    app.add_exception_handler(AccessTokenRejectedError, on_token_rejected)
    app.add_exception_handler(PasswordChangeRequiredError, on_password_change_required)
    app.add_exception_handler(PermissionDeniedError, on_forbidden)
    app.add_exception_handler(ServiceNotAllowedError, on_service_not_allowed)
    app.add_exception_handler(PermissionResolutionUnavailableError, on_service_unavailable)
    app.add_exception_handler(UserAlreadyInactiveError, on_already_inactive)
    app.add_exception_handler(AdminMinimumError, on_admin_minimum)
    app.add_exception_handler(SessionRevocationUnavailableError, on_service_unavailable)
    app.add_exception_handler(RoleIsProtectedError, on_role_is_protected)
    app.add_exception_handler(RoleNotFoundError, on_role_not_found)
    app.add_exception_handler(RoleAlreadyExistsError, on_role_already_exists)
    app.add_exception_handler(RoleInUseError, on_role_in_use)
    app.add_exception_handler(UserWithoutRolesError, on_user_without_roles)
    app.add_exception_handler(JobTitleDirectoryUnavailableError, on_service_unavailable)
    app.add_exception_handler(InvitationConflictError, on_invitation_conflict)
    app.add_exception_handler(OperationKeyConflictError, on_operation_key_conflict)
    app.add_exception_handler(StructureReadDeniedError, on_structure_read_denied)
    app.add_exception_handler(StructureUnavailableError, on_service_unavailable)
    app.add_exception_handler(InvitationChangedDuringCancellationError, on_service_unavailable)
    app.add_exception_handler(TemporaryPasswordUnavailableError, on_service_unavailable)
    app.add_exception_handler(TemporaryPasswordRevocationUnavailableError, on_service_unavailable)
    app.add_exception_handler(PropertyManagersUnavailableError, on_service_unavailable)
    app.add_exception_handler(ReactivationSupersededError, on_service_unavailable)
    app.add_exception_handler(IdempotencyKeyReusedError, on_idempotency_key_reused)
    app.add_exception_handler(LastPropertyManagerError, on_last_property_manager)
    app.add_exception_handler(PrimaryPropertyManagerError, on_primary_property_manager)


def _last_manager_details(exc: LastPropertyManagerError) -> dict[str, Any]:
    """`propertyIds` e, quando o org-api os manda, os nomes em `properties` (research D11)."""

    details: dict[str, Any] = {"propertyIds": list(exc.property_ids)}
    if exc.properties:
        details["properties"] = [
            {"propertyId": item.property_id, "propertyName": item.property_name}
            for item in exc.properties
        ]

    return details


def _present_block(block: PrimaryManagerBlock) -> dict[str, Any]:
    """Item de `details.properties`; `name` omitido para quem nao tem nome (pesquisa D9);
    `jobTitleName` e `linkPropertyName` so quando obtidos (research D10)."""

    return {
        "propertyId": block.property_id,
        "propertyName": block.property_name,
        "remainingManagers": [_present_remaining(manager) for manager in block.remaining_managers],
    }


def _present_remaining(manager: RemainingManager) -> dict[str, str]:
    optional = {
        "name": manager.name,
        "jobTitleName": manager.job_title_name,
        "linkPropertyName": manager.link_property_name,
    }

    return {"id": manager.user_id} | {
        key: value for key, value in optional.items() if value is not None
    }


def _first_field_details(errors: list[Any]) -> dict[str, str]:
    for error in errors:
        location = [part for part in error.get("loc", ()) if isinstance(part, str)]
        names = [part for part in location if part not in {"body", "query", "path", "header"}]
        if not names:
            continue
        if error.get("type") in FORMAT_REASONS:
            # Nos campos da SPEC-021, o campo aninhado vem com o caminho completo, como
            # `address.postalCode`; os demais campos continuam so com o ultimo nome.
            return {"field": ".".join(names), "reason": error["type"]}
        return {"field": names[-1]}

    return {}
