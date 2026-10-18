"""`getJobTitleRoles` e `replaceJobTitleRoles`: os perfis do cargo (TASK-USER-010, ADR-030).

Os perfis do cargo sao um modelo: o convite copia, e mudar depois nao altera quem ja
ocupa o cargo nem invalida o cache de autorizacao de ninguem.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from users_api.application.errors import (
    InvalidFieldError,
    PermissionDeniedError,
    RoleIsProtectedError,
)
from users_api.application.ports.audit_trail import AuditTrail
from users_api.application.ports.job_title_roles import (
    JobTitleDirectory,
    JobTitleRolesRepository,
)
from users_api.domain.audit import AuditAction, AuditEvent
from users_api.domain.authorization import ADMIN_ROLE_CODE
from users_api.domain.job_title_roles import ACTIVE_JOB_TITLE_STATUS, RoleRef
from users_api.domain.permissions import JOB_TITLE_ROLES_UPDATE, ROLES_READ, Principal


class JobTitleRolesService:
    def __init__(
        self,
        repository: JobTitleRolesRepository,
        directory: JobTitleDirectory,
        audit_trail: AuditTrail,
    ) -> None:
        self._repository = repository
        self._directory = directory
        self._audit_trail = audit_trail

    def get(self, principal: Principal, job_title_id: str) -> tuple[RoleRef, ...]:
        """Cargo sem perfil ou desconhecido devolve lista vazia, sem consultar Estrutura."""

        _require(principal, ROLES_READ)

        return self._repository.list_roles(job_title_id)

    def replace(
        self,
        principal: Principal,
        job_title_id: str,
        codes: Sequence[str],
        access_token: str,
        correlation_id: str | None,
    ) -> tuple[RoleRef, ...]:
        """Substitui a lista inteira. Valida tudo antes de gravar: nada muda numa recusa."""

        _require(principal, JOB_TITLE_ROLES_UPDATE)

        # O cargo nunca fica sem perfil (contrato, ADR-030).
        if not codes:
            raise InvalidFieldError("roles")
        if ADMIN_ROLE_CODE in codes:
            raise RoleIsProtectedError
        if set(codes) - self._repository.existing_role_codes(codes):
            raise InvalidFieldError("roles")

        # Sem resposta de Estrutura, JobTitleDirectoryUnavailableError sobe: HTTP 503.
        status = self._directory.get_status(job_title_id, access_token, correlation_id)
        if status != ACTIVE_JOB_TITLE_STATUS:
            raise InvalidFieldError("jobTitleId")

        roles = self._repository.replace(job_title_id, codes)
        self._audit_trail.record(
            AuditEvent(
                event_id=str(uuid.uuid4()),
                action=AuditAction.JOB_TITLE_ROLES_REPLACED,
                resource_type="jobTitleRoles",
                resource_id=job_title_id,
                user_id=None,
                correlation_id=correlation_id,
                metadata={"roles": [role.code for role in roles]},
            )
        )

        return roles


def _require(principal: Principal, permission: str) -> None:
    if not principal.has_unrestricted(permission):
        raise PermissionDeniedError(permission)
