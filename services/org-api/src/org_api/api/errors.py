"""Conversao dos erros do org-api em respostas HTTP no envelope padrao.

Codigos do catalogo do ADR-019; as mensagens nunca ecoam o valor recebido (ADR-011).
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sura_common.formats import REASONS as FORMAT_REASONS
from sura_common.responses import build_error_response

from org_api.api.access_audit import record_access_denied
from org_api.api.internal_auth import ServiceNotAllowedError
from org_api.application.errors import (
    AddressNotFoundError,
    CompanyNotFoundError,
    DependencyUnavailableError,
    ExportLimitExceededError,
    InvalidJobTitleParentError,
    JobTitleAlreadyExistsError,
    JobTitleHasLinkedUsersError,
    JobTitleHierarchyCycleError,
    JobTitleInUseError,
    JobTitleNotFoundError,
    JobTitlesNotListedError,
    PermissionDeniedError,
    PreconditionFailedError,
    PreconditionRequiredError,
    PropertyAlreadyExistsError,
    PropertyHasLinkedUsersError,
    PropertyNotFoundError,
    PropertyTypeSectorRemovalBlockedError,
    SectorAlreadyExistsError,
    SectorHasLinkedUsersError,
    SectorJobTitleRemovalBlockedError,
    SectorNotFoundError,
    SectorsNotListedError,
    StructureConfirmationError,
    UnknownJobTitlesError,
    UnknownSectorsError,
)
from org_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PasswordChangeRequiredError,
    PermissionResolutionUnavailableError,
)
from org_api.application.user_manager_change_service import OperationIdConflictError
from org_api.domain.audit import AuditAction
from org_api.domain.job_title import (
    JobTitleAlreadyActiveError,
    JobTitleAlreadyInactiveError,
)
from org_api.domain.property import (
    PropertyAlreadyInactiveError,
    PropertyNotInactiveError,
)
from org_api.domain.property_managers import PropertyManagersInvalidError
from org_api.domain.property_sector_managers import SectorManagersInvalidError
from org_api.domain.sector import SectorAlreadyActiveError, SectorAlreadyInactiveError
from org_api.domain.user_manager_change import (
    UserIsLastPropertyManagerError,
    UserIsPrimaryPropertyManagerError,
    UserManagerChangeInvalidError,
)

VALIDATION_ERROR_CODE = "VALIDATION_ERROR"
VALIDATION_ERROR_MESSAGE = "Um ou mais campos são inválidos."
EXPORT_LIMIT_EXCEEDED_REASON = "export_limit_exceeded"
AUTH_ACCESS_TOKEN_FAILED_CODE = "AUTH_ACCESS_TOKEN_FAILED"
AUTH_ACCESS_TOKEN_FAILED_MESSAGE = "Não foi possível autenticar com o token informado."
AUTH_PASSWORD_CHANGE_REQUIRED_CODE = "AUTH_PASSWORD_CHANGE_REQUIRED"
AUTH_PASSWORD_CHANGE_REQUIRED_MESSAGE = "Troque sua senha para continuar."
FORBIDDEN_CODE = "FORBIDDEN"
FORBIDDEN_MESSAGE = "Você não tem permissão para esta ação."
PROPERTY_NOT_FOUND_CODE = "PROPERTY_NOT_FOUND"
PROPERTY_NOT_FOUND_MESSAGE = "Propriedade não encontrada."
PROPERTY_ALREADY_EXISTS_CODE = "PROPERTY_ALREADY_EXISTS"
PROPERTY_ALREADY_EXISTS_MESSAGE = "Já existe uma propriedade cadastrada com este CNPJ."
# Consulta de empresa por CNPJ (TASK-ORG-054, ADR-033). Mensagem do exemplo do contrato.
COMPANY_NOT_FOUND_CODE = "COMPANY_NOT_FOUND"
COMPANY_NOT_FOUND_MESSAGE = "Não encontramos os dados deste CNPJ. Preencha o nome manualmente."
ADDRESS_NOT_FOUND_CODE = "ADDRESS_NOT_FOUND"
ADDRESS_NOT_FOUND_MESSAGE = (
    "Não encontramos o endereço deste CEP. Preencha os dados manualmente."
)
PROPERTY_ALREADY_INACTIVE_CODE = "PROPERTY_ALREADY_INACTIVE"
PROPERTY_ALREADY_INACTIVE_MESSAGE = "A propriedade já está inativa."
PROPERTY_NOT_INACTIVE_CODE = "PROPERTY_NOT_INACTIVE"
PROPERTY_NOT_INACTIVE_MESSAGE = "A propriedade não está inativa."
PROPERTY_HAS_LINKED_USERS_CODE = PropertyHasLinkedUsersError.code
PROPERTY_HAS_LINKED_USERS_MESSAGE = "A propriedade possui colaboradores vinculados."
SECTOR_ALREADY_EXISTS_CODE = "SECTOR_ALREADY_EXISTS"
SECTOR_ALREADY_EXISTS_MESSAGE = "Já existe um setor cadastrado com este nome."
SECTOR_NOT_FOUND_CODE = "SECTOR_NOT_FOUND"
SECTOR_NOT_FOUND_MESSAGE = "Setor não encontrado."
SECTOR_ALREADY_INACTIVE_CODE = "SECTOR_ALREADY_INACTIVE"
SECTOR_ALREADY_INACTIVE_MESSAGE = "O setor já está inativo."
SECTOR_ALREADY_ACTIVE_CODE = "SECTOR_ALREADY_ACTIVE"
SECTOR_ALREADY_ACTIVE_MESSAGE = "O setor já está ativo."
SECTOR_HAS_LINKED_USERS_CODE = SectorHasLinkedUsersError.code
SECTOR_HAS_LINKED_USERS_MESSAGE = "O setor possui vínculos ativos."
PRECONDITION_FAILED_CODE = "PRECONDITION_FAILED"
PRECONDITION_FAILED_MESSAGE = "O registro foi alterado por outra pessoa. Recarregue e tente novamente."
PRECONDITION_REQUIRED_CODE = "PRECONDITION_REQUIRED"
PRECONDITION_REQUIRED_MESSAGE = "Informe a versão do registro no header If-Match."
PROPERTY_TYPE_SECTOR_REMOVAL_BLOCKED_CODE = PropertyTypeSectorRemovalBlockedError.code
PROPERTY_TYPE_SECTOR_REMOVAL_BLOCKED_MESSAGE = (
    "O setor possui colaboradores vinculados em propriedades do tipo."
)
JOB_TITLE_NOT_FOUND_CODE = "JOB_TITLE_NOT_FOUND"
JOB_TITLE_NOT_FOUND_MESSAGE = "Cargo não encontrado."
JOB_TITLE_ALREADY_EXISTS_CODE = "JOB_TITLE_ALREADY_EXISTS"
JOB_TITLE_ALREADY_EXISTS_MESSAGE = "Já existe um cargo com este nome."
JOB_TITLE_ALREADY_ACTIVE_CODE = "JOB_TITLE_ALREADY_ACTIVE"
JOB_TITLE_ALREADY_ACTIVE_MESSAGE = "O cargo já está ativo."
JOB_TITLE_ALREADY_INACTIVE_CODE = "JOB_TITLE_ALREADY_INACTIVE"
JOB_TITLE_ALREADY_INACTIVE_MESSAGE = "O cargo já está inativo."
JOB_TITLE_HAS_LINKED_USERS_CODE = JobTitleHasLinkedUsersError.code
JOB_TITLE_HAS_LINKED_USERS_MESSAGE = "O cargo possui ocupantes ativos."
SECTOR_JOB_TITLE_REMOVAL_BLOCKED_CODE = SectorJobTitleRemovalBlockedError.code
SECTOR_JOB_TITLE_REMOVAL_BLOCKED_MESSAGE = "O cargo possui ocupantes no setor."
JOB_TITLE_IN_USE_CODE = JobTitleInUseError.code
JOB_TITLE_IN_USE_MESSAGE = "O cargo está em uso e não pode ser excluído. Inative-o."
JOB_TITLE_HIERARCHY_CYCLE_CODE = "JOB_TITLE_HIERARCHY_CYCLE"
JOB_TITLE_HIERARCHY_CYCLE_MESSAGE = "O cargo superior escolhido está abaixo deste cargo."
# Operacoes internas sobre os responsaveis (SPEC-013); mensagens dos exemplos dos
# contratos de Estrutura Organizacional e de Usuarios.
USER_IS_LAST_PROPERTY_MANAGER_CODE = "USER_IS_LAST_PROPERTY_MANAGER"
USER_IS_LAST_PROPERTY_MANAGER_MESSAGE = "O usuário é o último responsável de uma propriedade."
USER_IS_PRIMARY_PROPERTY_MANAGER_CODE = "USER_IS_PRIMARY_PROPERTY_MANAGER"
USER_IS_PRIMARY_PROPERTY_MANAGER_MESSAGE = (
    "O usuário é o responsável principal de uma propriedade."
)
OPERATION_ID_CONFLICT_CODE = "OPERATION_ID_CONFLICT"
OPERATION_ID_CONFLICT_MESSAGE = "A chave da operação já foi usada com outro corpo."
INTERNAL_ERROR_CODE = "INTERNAL_ERROR"
INTERNAL_ERROR_MESSAGE = "Não foi possível concluir a operação. Tente novamente mais tarde."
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
    """HTTP 400 `VALIDATION_ERROR`, informando o campo recusado sem o valor.

    Nos campos da SPEC-021 (CNPJ, CEP e telefone), `details.reason` traz o motivo da
    recusa (pesquisa D6 da spec; ADR-011).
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

    async def on_validation(request: Request, exc: ValidationError) -> JSONResponse:
        del request
        return validation_error_response(list(exc.errors()))

    async def on_export_limit(request: Request, exc: ExportLimitExceededError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_400_BAD_REQUEST,
            VALIDATION_ERROR_CODE,
            VALIDATION_ERROR_MESSAGE,
            {"reason": EXPORT_LIMIT_EXCEEDED_REASON},
        )

    async def on_managers_invalid(
        request: Request, exc: PropertyManagersInvalidError
    ) -> JSONResponse:
        # `managers` ou `managers[<posicao>].id`, sem o valor (SPEC-013, research D3).
        del request
        return validation_error_response([{"loc": ("body", exc.field)}])

    async def on_sector_managers_invalid(
        request: Request, exc: SectorManagersInvalidError
    ) -> JSONResponse:
        # `managers` ou `managers[<posicao>].userId`, sem o valor (SPEC-009).
        del request
        return validation_error_response([{"loc": ("body", exc.field)}])

    async def on_change_invalid(
        request: Request, exc: UserManagerChangeInvalidError
    ) -> JSONResponse:
        del request
        return validation_error_response([{"loc": ("body", exc.field)}])

    async def on_last_manager(
        request: Request, exc: UserIsLastPropertyManagerError
    ) -> JSONResponse:
        del request
        return error_response(
            status.HTTP_409_CONFLICT,
            USER_IS_LAST_PROPERTY_MANAGER_CODE,
            USER_IS_LAST_PROPERTY_MANAGER_MESSAGE,
            {
                "propertyIds": list(exc.property_ids),
                # O nome da propriedade para o bloqueio na tela (SPEC-013, research D11).
                "properties": [
                    {"propertyId": item.property_id, "propertyName": item.property_name}
                    for item in exc.properties
                ],
            },
        )

    async def on_primary_manager(
        request: Request, exc: UserIsPrimaryPropertyManagerError
    ) -> JSONResponse:
        del request
        return error_response(
            status.HTTP_409_CONFLICT,
            USER_IS_PRIMARY_PROPERTY_MANAGER_CODE,
            USER_IS_PRIMARY_PROPERTY_MANAGER_MESSAGE,
            {
                "properties": [
                    {
                        "propertyId": block.property_id,
                        "propertyName": block.property_name,
                        "remainingManagerIds": list(block.remaining_manager_ids),
                    }
                    for block in exc.properties
                ]
            },
        )

    async def on_operation_conflict(
        request: Request, exc: OperationIdConflictError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            OPERATION_ID_CONFLICT_CODE,
            OPERATION_ID_CONFLICT_MESSAGE,
        )

    async def on_service_not_allowed(
        request: Request, exc: ServiceNotAllowedError
    ) -> JSONResponse:
        # O servico chamador nao esta em `x-sura-consumidor` da operacao (ADR-031).
        del request, exc
        return error_response(status.HTTP_403_FORBIDDEN, FORBIDDEN_CODE, FORBIDDEN_MESSAGE)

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

    async def on_not_found(request: Request, exc: PropertyNotFoundError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_404_NOT_FOUND,
            PROPERTY_NOT_FOUND_CODE,
            PROPERTY_NOT_FOUND_MESSAGE,
        )

    async def on_company_not_found(request: Request, exc: CompanyNotFoundError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_404_NOT_FOUND,
            COMPANY_NOT_FOUND_CODE,
            COMPANY_NOT_FOUND_MESSAGE,
        )

    async def on_address_not_found(request: Request, exc: AddressNotFoundError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_404_NOT_FOUND,
            ADDRESS_NOT_FOUND_CODE,
            ADDRESS_NOT_FOUND_MESSAGE,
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

    async def on_not_inactive(request: Request, exc: PropertyNotInactiveError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            PROPERTY_NOT_INACTIVE_CODE,
            PROPERTY_NOT_INACTIVE_MESSAGE,
        )

    async def on_linked_users(request: Request, exc: PropertyHasLinkedUsersError) -> JSONResponse:
        del request
        return error_response(
            status.HTTP_409_CONFLICT,
            PROPERTY_HAS_LINKED_USERS_CODE,
            PROPERTY_HAS_LINKED_USERS_MESSAGE,
            exc.details,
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

    async def on_sector_not_found(request: Request, exc: SectorNotFoundError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_404_NOT_FOUND,
            SECTOR_NOT_FOUND_CODE,
            SECTOR_NOT_FOUND_MESSAGE,
        )

    async def on_sector_already_inactive(
        request: Request,
        exc: SectorAlreadyInactiveError,
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            SECTOR_ALREADY_INACTIVE_CODE,
            SECTOR_ALREADY_INACTIVE_MESSAGE,
        )

    async def on_sector_already_active(
        request: Request,
        exc: SectorAlreadyActiveError,
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            SECTOR_ALREADY_ACTIVE_CODE,
            SECTOR_ALREADY_ACTIVE_MESSAGE,
        )

    async def on_sector_linked_users(
        request: Request,
        exc: SectorHasLinkedUsersError,
    ) -> JSONResponse:
        del request
        return error_response(
            status.HTTP_409_CONFLICT,
            SECTOR_HAS_LINKED_USERS_CODE,
            SECTOR_HAS_LINKED_USERS_MESSAGE,
            exc.details,
        )

    async def on_precondition_failed(
        request: Request,
        exc: PreconditionFailedError,
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_412_PRECONDITION_FAILED,
            PRECONDITION_FAILED_CODE,
            PRECONDITION_FAILED_MESSAGE,
        )

    async def on_precondition_required(
        request: Request,
        exc: PreconditionRequiredError,
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_428_PRECONDITION_REQUIRED,
            PRECONDITION_REQUIRED_CODE,
            PRECONDITION_REQUIRED_MESSAGE,
        )

    async def on_unknown_job_titles(
        request: Request,
        exc: UnknownJobTitlesError,
    ) -> JSONResponse:
        del request, exc
        return validation_error_response([{"loc": ("body", "jobTitleIds")}])

    async def on_unknown_sectors(request: Request, exc: UnknownSectorsError) -> JSONResponse:
        del request, exc
        return validation_error_response([{"loc": ("body", "sectorIds")}])

    async def on_sectors_not_listed(request: Request, exc: SectorsNotListedError) -> JSONResponse:
        del request, exc
        return validation_error_response([{"loc": ("query", "sectorId")}])

    async def on_job_titles_not_listed(
        request: Request, exc: JobTitlesNotListedError
    ) -> JSONResponse:
        del request, exc
        return validation_error_response([{"loc": ("query", "jobTitleId")}])

    async def on_sector_removal_blocked(
        request: Request,
        exc: PropertyTypeSectorRemovalBlockedError,
    ) -> JSONResponse:
        del request
        return error_response(
            status.HTTP_409_CONFLICT,
            PROPERTY_TYPE_SECTOR_REMOVAL_BLOCKED_CODE,
            PROPERTY_TYPE_SECTOR_REMOVAL_BLOCKED_MESSAGE,
            exc.details,
        )

    async def on_job_title_not_found(request: Request, exc: JobTitleNotFoundError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_404_NOT_FOUND,
            JOB_TITLE_NOT_FOUND_CODE,
            JOB_TITLE_NOT_FOUND_MESSAGE,
        )

    async def on_job_title_already_exists(
        request: Request, exc: JobTitleAlreadyExistsError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            JOB_TITLE_ALREADY_EXISTS_CODE,
            JOB_TITLE_ALREADY_EXISTS_MESSAGE,
        )

    async def on_job_title_already_active(
        request: Request, exc: JobTitleAlreadyActiveError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            JOB_TITLE_ALREADY_ACTIVE_CODE,
            JOB_TITLE_ALREADY_ACTIVE_MESSAGE,
        )

    async def on_job_title_already_inactive(
        request: Request, exc: JobTitleAlreadyInactiveError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            JOB_TITLE_ALREADY_INACTIVE_CODE,
            JOB_TITLE_ALREADY_INACTIVE_MESSAGE,
        )

    async def on_job_title_linked_users(
        request: Request, exc: JobTitleHasLinkedUsersError
    ) -> JSONResponse:
        del request
        return error_response(
            status.HTTP_409_CONFLICT,
            JOB_TITLE_HAS_LINKED_USERS_CODE,
            JOB_TITLE_HAS_LINKED_USERS_MESSAGE,
            exc.details,
        )

    async def on_sector_job_title_removal_blocked(
        request: Request, exc: SectorJobTitleRemovalBlockedError
    ) -> JSONResponse:
        del request
        return error_response(
            status.HTTP_409_CONFLICT,
            SECTOR_JOB_TITLE_REMOVAL_BLOCKED_CODE,
            SECTOR_JOB_TITLE_REMOVAL_BLOCKED_MESSAGE,
            exc.details,
        )

    async def on_job_title_in_use(request: Request, exc: JobTitleInUseError) -> JSONResponse:
        del request
        return error_response(
            status.HTTP_409_CONFLICT,
            JOB_TITLE_IN_USE_CODE,
            JOB_TITLE_IN_USE_MESSAGE,
            exc.details,
        )

    async def on_invalid_job_title_parent(
        request: Request, exc: InvalidJobTitleParentError
    ) -> JSONResponse:
        del request, exc
        return validation_error_response([{"loc": ("body", "parentJobTitleId")}])

    async def on_job_title_hierarchy_cycle(
        request: Request, exc: JobTitleHierarchyCycleError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            JOB_TITLE_HIERARCHY_CYCLE_CODE,
            JOB_TITLE_HIERARCHY_CYCLE_MESSAGE,
        )

    async def on_permission_unavailable(request: Request, exc: Exception) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            SERVICE_UNAVAILABLE_CODE,
            SERVICE_UNAVAILABLE_MESSAGE,
        )

    async def on_structure_confirmation(
        request: Request, exc: StructureConfirmationError
    ) -> JSONResponse:
        return error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            INTERNAL_ERROR_CODE,
            INTERNAL_ERROR_MESSAGE,
        )

    async def on_dependency_unavailable(request: Request, exc: Exception) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            SERVICE_UNAVAILABLE_CODE,
            SERVICE_UNAVAILABLE_MESSAGE,
        )

    app.add_exception_handler(RequestValidationError, on_request_validation)
    app.add_exception_handler(ValidationError, on_validation)
    app.add_exception_handler(PropertyManagersInvalidError, on_managers_invalid)
    app.add_exception_handler(SectorManagersInvalidError, on_sector_managers_invalid)
    app.add_exception_handler(UserManagerChangeInvalidError, on_change_invalid)
    app.add_exception_handler(UserIsLastPropertyManagerError, on_last_manager)
    app.add_exception_handler(UserIsPrimaryPropertyManagerError, on_primary_manager)
    app.add_exception_handler(OperationIdConflictError, on_operation_conflict)
    app.add_exception_handler(ServiceNotAllowedError, on_service_not_allowed)
    app.add_exception_handler(AccessTokenRejectedError, on_token_rejected)
    app.add_exception_handler(PasswordChangeRequiredError, on_password_change_required)
    app.add_exception_handler(PermissionDeniedError, on_forbidden)
    app.add_exception_handler(PropertyNotFoundError, on_not_found)
    app.add_exception_handler(PropertyAlreadyExistsError, on_already_exists)
    app.add_exception_handler(CompanyNotFoundError, on_company_not_found)
    app.add_exception_handler(AddressNotFoundError, on_address_not_found)
    app.add_exception_handler(PropertyAlreadyInactiveError, on_already_inactive)
    app.add_exception_handler(PropertyNotInactiveError, on_not_inactive)
    app.add_exception_handler(PropertyHasLinkedUsersError, on_linked_users)
    app.add_exception_handler(ExportLimitExceededError, on_export_limit)
    app.add_exception_handler(SectorAlreadyExistsError, on_sector_already_exists)
    app.add_exception_handler(UnknownJobTitlesError, on_unknown_job_titles)
    app.add_exception_handler(SectorNotFoundError, on_sector_not_found)
    app.add_exception_handler(SectorAlreadyInactiveError, on_sector_already_inactive)
    app.add_exception_handler(SectorAlreadyActiveError, on_sector_already_active)
    app.add_exception_handler(SectorHasLinkedUsersError, on_sector_linked_users)
    app.add_exception_handler(PreconditionFailedError, on_precondition_failed)
    app.add_exception_handler(PreconditionRequiredError, on_precondition_required)
    app.add_exception_handler(UnknownSectorsError, on_unknown_sectors)
    app.add_exception_handler(SectorsNotListedError, on_sectors_not_listed)
    app.add_exception_handler(JobTitlesNotListedError, on_job_titles_not_listed)
    app.add_exception_handler(PropertyTypeSectorRemovalBlockedError, on_sector_removal_blocked)
    app.add_exception_handler(JobTitleNotFoundError, on_job_title_not_found)
    app.add_exception_handler(JobTitleAlreadyExistsError, on_job_title_already_exists)
    app.add_exception_handler(JobTitleAlreadyActiveError, on_job_title_already_active)
    app.add_exception_handler(JobTitleAlreadyInactiveError, on_job_title_already_inactive)
    app.add_exception_handler(JobTitleHasLinkedUsersError, on_job_title_linked_users)
    app.add_exception_handler(
        SectorJobTitleRemovalBlockedError, on_sector_job_title_removal_blocked
    )
    app.add_exception_handler(JobTitleInUseError, on_job_title_in_use)
    app.add_exception_handler(InvalidJobTitleParentError, on_invalid_job_title_parent)
    app.add_exception_handler(JobTitleHierarchyCycleError, on_job_title_hierarchy_cycle)
    app.add_exception_handler(StructureConfirmationError, on_structure_confirmation)
    app.add_exception_handler(DependencyUnavailableError, on_dependency_unavailable)
    app.add_exception_handler(PermissionResolutionUnavailableError, on_permission_unavailable)


_LOCATION_PREFIXES = {"body", "query", "path", "header"}


def _list_field(location: list[Any]) -> str | None:
    """`details.field` das listas de responsaveis (SPEC-013).

    Um item de `managers` aparece como `managers[<posicao>].<campo>`, como na tabela de
    recusas de `createProperty`; nas operacoes internas, qualquer erro em
    `primaryManagers` aparece como `primaryManagers`, como no contrato.
    """

    if not location:
        return None
    if location[0] == "primaryManagers":
        return "primaryManagers"
    if location[0] == "managers" and len(location) >= 3 and isinstance(location[1], int):
        return f"managers[{location[1]}].{location[2]}"

    return None


def _first_field_details(errors: list[Any]) -> dict[str, str]:
    for error in errors:
        location = list(error.get("loc", ()))
        # So o primeiro elemento indica onde o campo veio; um campo pode se chamar `query`,
        # como o parametro de `listPropertyManagers` (TASK-ORG-020).
        if location and location[0] in _LOCATION_PREFIXES:
            location = location[1:]
        list_field = _list_field(location)
        if list_field is not None:
            return {"field": list_field}
        names = [part for part in location if isinstance(part, str)]
        if names:
            details = {"field": names[-1]}
            if error.get("type") in FORMAT_REASONS:
                details["reason"] = error["type"]
            return details

    return {}
