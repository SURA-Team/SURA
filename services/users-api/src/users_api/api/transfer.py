"""`transferUser` (`POST /api/v1/users/{id}/transfer`, TASK-USER-017).

Fica num modulo proprio, com o schema, as dependencias e o tratamento do
`USER_WITHOUT_ROLES`, do `TRANSFER_SAME_DESTINATION` e do `USER_LINK_CHANGED`, para nao
misturar a transferencia com as rotas existentes.

Com a SPEC-013 (ADR-040), o corpo aceita `primaryManagers`, e a resposta passa a
`TransferEnvelope`: `warnings`, no nivel de topo, ao lado de `data`, so quando ha aviso.

Com a SPEC-018, o corpo aceita `expectedLink`, o vinculo que o cliente mostrou a quem
transfere; sem ele, a operacao responde como antes.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends, FastAPI, Path, Request, status
from fastapi.responses import JSONResponse
from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    StringConstraints,
    ValidationError,
    field_validator,
)
from sura_common.responses import build_success_response

from users_api.api.dependencies import (
    get_access_token,
    get_audit_trail,
    get_authorization_cache_invalidator,
    get_chat_member_sync,
    get_correlation_id,
    get_job_title_hierarchy,
    get_principal,
    get_property_managers,
    get_session_factory,
    get_structure_directory,
    get_structure_names,
    get_user_directory,
    get_user_repository,
    get_users_settings,
)
from users_api.api.errors import error_response
from users_api.api.routes import _present_user, _validate_query, primary_manager_choices
from users_api.api.schemas import (
    ROLE_CODE_PATTERN,
    NoQuery,
    OfficialLinkInput,
    PrimaryManagers,
    refuse_null_primary_managers,
)
from users_api.application.errors import (
    TransferSameDestinationError,
    UserLinkChangedError,
    UserWithoutRolesError,
)
from users_api.application.ports.audit_trail import AuditTrail
from users_api.application.ports.authorization_cache_invalidator import (
    AuthorizationCacheInvalidator,
)
from users_api.application.ports.chat_member_sync import ChatMemberSync
from users_api.application.ports.invitation import StructureDirectory
from users_api.application.ports.property_managers import PropertyManagers
from users_api.application.ports.structure_names import StructureNames
from users_api.application.ports.transfer import JobTitleHierarchy, TransferRepository
from users_api.application.ports.user_directory import UserDirectory
from users_api.application.ports.user_repository import UserRepository
from users_api.application.user_transfer_service import UserTransferService
from users_api.domain.permissions import Principal
from users_api.domain.property_managers import PropertyManagerWarning
from users_api.domain.transfer import TransferRequest
from users_api.domain.user_query import OfficialLinkIds
from users_api.infrastructure.postgres_transfer_repository import (
    PostgresTransferRepository,
)

USER_WITHOUT_ROLES_CODE = "USER_WITHOUT_ROLES"
USER_WITHOUT_ROLES_MESSAGE = "O usuário precisa ter ao menos um perfil."
TRANSFER_SAME_DESTINATION_CODE = "TRANSFER_SAME_DESTINATION"
TRANSFER_SAME_DESTINATION_MESSAGE = "O destino é igual ao vínculo atual do usuário."
USER_LINK_CHANGED_CODE = "USER_LINK_CHANGED"
USER_LINK_CHANGED_MESSAGE = "O vínculo do usuário mudou. Atualize os dados e tente de novo."

transfer_router = APIRouter(prefix="/api/v1/users", tags=["Usuários"])

LinkId = Annotated[str, StringConstraints(min_length=1, max_length=64)]
RoleCode = Annotated[str, StringConstraints(pattern=ROLE_CODE_PATTERN)]


def _expected_link(value: object) -> OfficialLinkInput:
    """Qualquer recusa, inclusive nulo e campo interno, sai com `details.field` igual a
    `expectedLink`: `sectorId` e `jobTitleId` sozinhos identificam o destino."""

    try:
        return OfficialLinkInput.model_validate(value)
    except ValidationError:
        raise ValueError("expectedLink invalido.") from None


# `TransferInput.expectedLink`. O validador so roda quando o campo vem no corpo (ADR-011).
ExpectedLink = Annotated[OfficialLinkInput | None, BeforeValidator(_expected_link)]


class TransferInput(BaseModel):
    """`TransferInput` do contrato: destino completo e, na troca de cargo, `roles`.

    Campos desconhecidos e `roles: null` sao recusados (ADR-011). Se o cargo muda, o
    servico decide, porque depende do vinculo atual. `primaryManagers` e o novo principal
    de cada propriedade em que o usuario e o principal (SPEC-013, FR-013). `expectedLink`
    e o vinculo que o usuario deve ter agora (SPEC-018).
    """

    model_config = ConfigDict(extra="forbid")

    propertyId: LinkId
    sectorId: LinkId
    jobTitleId: LinkId
    roles: list[RoleCode] | None = None
    primaryManagers: PrimaryManagers | None = None
    expectedLink: ExpectedLink = None

    @field_validator("primaryManagers", mode="before")
    @classmethod
    def _primary_managers_sem_nulo(cls, value: object) -> object:
        return refuse_null_primary_managers(value)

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


def get_user_transfer_service(
    repository: Annotated[TransferRepository, Depends(get_transfer_repository)],
    users: Annotated[UserDirectory, Depends(get_user_directory)],
    structure: Annotated[StructureDirectory, Depends(get_structure_directory)],
    hierarchy: Annotated[JobTitleHierarchy, Depends(get_job_title_hierarchy)],
    invalidator: Annotated[
        AuthorizationCacheInvalidator, Depends(get_authorization_cache_invalidator)
    ],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
    property_managers: Annotated[PropertyManagers, Depends(get_property_managers)],
    names: Annotated[UserRepository, Depends(get_user_repository)],
    chat_members: Annotated[ChatMemberSync, Depends(get_chat_member_sync)],
    structure_names: Annotated[StructureNames, Depends(get_structure_names)],
) -> UserTransferService:
    return UserTransferService(
        repository,
        users,
        structure,
        hierarchy,
        invalidator,
        audit_trail,
        chat_members,
        property_managers=property_managers,
        names=names,
        structure_names=structure_names,
        env=get_users_settings().sura_env,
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
) -> dict[str, Any]:
    """Transferencia imediata; devolve o usuario com o novo vinculo oficial (ADR-016) e,
    se houver, os avisos sobre os responsaveis da propriedade (`TransferEnvelope`,
    SPEC-013)."""

    _validate_query(NoQuery, request)
    outcome = service.transfer(
        principal,
        user_id,
        TransferRequest(
            property_id=body.propertyId,
            sector_id=body.sectorId,
            job_title_id=body.jobTitleId,
            roles=tuple(body.roles) if body.roles is not None else None,
            primary_managers=primary_manager_choices(body.primaryManagers),
            expected_link=_link_ids(body.expectedLink),
        ),
        access_token,
        correlation_id,
    )

    # Os dados pessoais seguem a regra de `getUser`: completos para quem tem
    # `users.personalData.read`, mascarados para os demais (ADR-055, item 1; SPEC-018, D3).
    envelope: dict[str, Any] = dict(
        build_success_response(
            _present_user(outcome.view, with_manager=True, viewer=principal)
        )
    )
    # `warnings` e omitido quando nao ha aviso (`TransferEnvelope`).
    if outcome.warnings:
        envelope["warnings"] = [_present_warning(warning) for warning in outcome.warnings]

    return envelope


def _link_ids(link: OfficialLinkInput | None) -> OfficialLinkIds | None:
    if link is None:
        return None

    return OfficialLinkIds(link.propertyId, link.sectorId, link.jobTitleId)


def _present_warning(warning: PropertyManagerWarning) -> dict[str, str]:
    """Item de `TransferEnvelope.warnings`; `propertyName` so quando o org-api o informa."""

    item = {"code": warning.code, "propertyId": warning.property_id}
    if warning.property_name is not None:
        item["propertyName"] = warning.property_name

    return item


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

    async def on_link_changed(request: Request, exc: UserLinkChangedError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            USER_LINK_CHANGED_CODE,
            USER_LINK_CHANGED_MESSAGE,
        )

    app.add_exception_handler(UserWithoutRolesError, on_without_roles)
    app.add_exception_handler(TransferSameDestinationError, on_same_destination)
    app.add_exception_handler(UserLinkChangedError, on_link_changed)
