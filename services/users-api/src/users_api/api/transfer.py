"""`transferUser` (`POST /api/v1/users/{id}/transfer`, TASK-USER-017).

Fica num modulo proprio, com o schema, as dependencias e o tratamento do
`USER_WITHOUT_ROLES` e do `TRANSFER_SAME_DESTINATION`, para nao misturar a transferencia com as rotas existentes.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated, cast

from fastapi import APIRouter, Body, Depends, FastAPI, Path, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator
from sura_common.responses import SuccessResponse, build_success_response

from users_api.api.dependencies import (
    get_access_token,
    get_audit_trail,
    get_authorization_cache_invalidator,
    get_chat_member_sync,
    get_correlation_id,
    get_principal,
    get_session_factory,
    get_structure_directory,
    get_user_directory,
)
from users_api.api.errors import error_response
from users_api.api.routes import _present_user, _validate_query
from users_api.api.schemas import ROLE_CODE_PATTERN, NoQuery
from users_api.application.errors import (
    TransferSameDestinationError,
    UserWithoutRolesError,
)
from users_api.application.ports.audit_trail import AuditTrail
from users_api.application.ports.authorization_cache_invalidator import (
    AuthorizationCacheInvalidator,
)
from users_api.application.ports.chat_member_sync import ChatMemberSync
from users_api.application.ports.invitation import StructureDirectory
from users_api.application.ports.transfer import JobTitleHierarchy, TransferRepository
from users_api.application.ports.user_directory import UserDirectory
from users_api.application.user_transfer_service import UserTransferService
from users_api.domain.permissions import Principal
from users_api.domain.transfer import TransferRequest
from users_api.infrastructure.clients.org_api_job_title_hierarchy import (
    OrgApiJobTitleHierarchy,
)
from users_api.infrastructure.clients.org_api_structure_directory import (
    OrgApiStructureDirectory,
)
from users_api.infrastructure.postgres_transfer_repository import (
    PostgresTransferRepository,
)

USER_WITHOUT_ROLES_CODE = "USER_WITHOUT_ROLES"
USER_WITHOUT_ROLES_MESSAGE = "O usuário precisa ter ao menos um perfil."
TRANSFER_SAME_DESTINATION_CODE = "TRANSFER_SAME_DESTINATION"
TRANSFER_SAME_DESTINATION_MESSAGE = "O destino é igual ao vínculo atual do usuário."

transfer_router = APIRouter(prefix="/api/v1/users", tags=["Usuários"])

LinkId = Annotated[str, StringConstraints(min_length=1, max_length=64)]
RoleCode = Annotated[str, StringConstraints(pattern=ROLE_CODE_PATTERN)]


class TransferInput(BaseModel):
    """`TransferInput` do contrato: destino completo e, na troca de cargo, `roles`.

    Campos desconhecidos e `roles: null` sao recusados (ADR-011). Se o cargo muda, o
    servico decide, porque depende do vinculo atual.
    """

    model_config = ConfigDict(extra="forbid")

    propertyId: LinkId
    sectorId: LinkId
    jobTitleId: LinkId
    roles: list[RoleCode] | None = None

    @field_validator("roles", mode="before")
    @classmethod
    def _sem_nulo(cls, value: object) -> object:
        # So roda quando `roles` vem no corpo: ausente e diferente de nulo.
        if value is None:
            raise ValueError("roles nao aceita nulo.")
        return value

    @field_validator("roles")
    @classmethod
    def _sem_repeticao(cls, value: list[str] | None) -> list[str] | None:
        if value is not None and len(set(value)) != len(value):
            raise ValueError("Perfil repetido.")
        return value


def get_transfer_repository() -> TransferRepository:
    return PostgresTransferRepository(get_session_factory())


@lru_cache
def get_job_title_hierarchy() -> JobTitleHierarchy:
    # Mesmo cliente e circuit breaker da validacao do vinculo.
    return OrgApiJobTitleHierarchy(cast(OrgApiStructureDirectory, get_structure_directory()))


def get_user_transfer_service(
    repository: Annotated[TransferRepository, Depends(get_transfer_repository)],
    users: Annotated[UserDirectory, Depends(get_user_directory)],
    structure: Annotated[StructureDirectory, Depends(get_structure_directory)],
    hierarchy: Annotated[JobTitleHierarchy, Depends(get_job_title_hierarchy)],
    invalidator: Annotated[
        AuthorizationCacheInvalidator, Depends(get_authorization_cache_invalidator)
    ],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
    chat_members: Annotated[ChatMemberSync, Depends(get_chat_member_sync)],
) -> UserTransferService:
    return UserTransferService(
        repository, users, structure, hierarchy, invalidator, audit_trail, chat_members
    )


@transfer_router.post("/{id}/transfer", operation_id="transferUser")
def transfer_user(
    request: Request,
    user_id: Annotated[str, Path(alias="id", min_length=1, max_length=64)],
    body: Annotated[TransferInput, Body()],
    principal: Annotated[Principal, Depends(get_principal)],
    access_token: Annotated[str, Depends(get_access_token)],
    service: Annotated[UserTransferService, Depends(get_user_transfer_service)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> SuccessResponse:
    """Transferencia imediata; devolve o usuario com o novo vinculo oficial (ADR-016)."""

    _validate_query(NoQuery, request)
    view = service.transfer(
        principal,
        user_id,
        TransferRequest(
            property_id=body.propertyId,
            sector_id=body.sectorId,
            job_title_id=body.jobTitleId,
            roles=tuple(body.roles) if body.roles is not None else None,
        ),
        access_token,
        correlation_id,
    )

    return build_success_response(_present_user(view, with_manager=True))


def register_transfer_error_handlers(app: FastAPI) -> None:
    async def on_without_roles(request: Request, exc: UserWithoutRolesError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            USER_WITHOUT_ROLES_CODE,
            USER_WITHOUT_ROLES_MESSAGE,
        )

    async def on_same_destination(
        request: Request, exc: TransferSameDestinationError
    ) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            TRANSFER_SAME_DESTINATION_CODE,
            TRANSFER_SAME_DESTINATION_MESSAGE,
        )

    app.add_exception_handler(UserWithoutRolesError, on_without_roles)
    app.add_exception_handler(TransferSameDestinationError, on_same_destination)
