"""Detalhe e listagem de usuarios (TASK-USER-006, FEAT-USER-004, FEAT-USER-008).

Toda consulta exige `users.users.read` sem escopo e, antes de tudo, detecta os convites
vencidos, como as operacoes de convite (TASK-USER-005).

Os nomes do vinculo oficial e o gestor vem de Estrutura Organizacional no momento da
consulta, uma vez por identificador distinto; sem Estrutura, 503 (decisao de 2026-10-21).
O gestor e o responsavel da propriedade do vinculo (RN-ORG-115).

PENDENTE: o responsavel do Setor x Propriedade (RN-ORG-114), que o contrato de Estrutura
ainda nao expoe; a avaliacao de escopo do ADR-007 (criterio 4), sem a qual so a permissao
sem escopo consulta (fail closed); e CPF, endereco e documentos, que ainda nao existem no
servico.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from users_api.application.errors import UserNotFoundError
from users_api.application.invitation_service import expire_overdue
from users_api.application.permission_checks import require_unrestricted
from users_api.application.ports.audit_trail import AuditTrail
from users_api.application.ports.invitation import (
    InvitationRepository,
    StructureDirectory,
)
from users_api.application.ports.user_directory import UserDirectory
from users_api.domain.invitation import NamedRef, OfficialLinkNames
from users_api.domain.permissions import USERS_READ, Principal
from users_api.domain.user_query import UserRecord


@dataclass(frozen=True, slots=True)
class UserView:
    """O usuario com os nomes do vinculo e o gestor, resolvidos em Estrutura."""

    record: UserRecord
    link: OfficialLinkNames | None
    # Nulo sem vinculo ou quando a propriedade nao tem responsavel.
    manager: NamedRef | None


class UserQueries:
    def __init__(
        self,
        users: UserDirectory,
        invitations: InvitationRepository,
        structure: StructureDirectory,
        audit_trail: AuditTrail,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._users = users
        self._invitations = invitations
        self._structure = structure
        self._audit_trail = audit_trail
        self._clock = clock or (lambda: datetime.now(UTC))

    def get(
        self,
        principal: Principal,
        user_id: str,
        access_token: str,
        correlation_id: str | None,
    ) -> UserView:
        """Detalhe; o usuario inativo tambem e consultado."""

        require_unrestricted(principal, USERS_READ)
        self._expire(correlation_id)

        record = self._users.get(user_id)
        if record is None:
            raise UserNotFoundError
        [view] = self._present((record,), access_token, correlation_id)

        return view

    def _present(
        self,
        records: tuple[UserRecord, ...],
        access_token: str,
        correlation_id: str | None,
    ) -> tuple[UserView, ...]:
        """Os usuarios com os nomes de Estrutura; sem nenhum vinculo, nao consulta Estrutura."""

        links = [record.link for record in records if record.link is not None]
        if not links:
            return tuple(UserView(record, None, None) for record in records)

        names = self._structure.names(
            [link.property_id for link in links],
            [link.sector_id for link in links],
            [link.job_title_id for link in links],
            access_token,
            correlation_id,
        )

        return tuple(
            UserView(
                record,
                names.link(record.link.property_id, record.link.sector_id, record.link.job_title_id),
                names.managers.get(record.link.property_id),
            )
            if record.link is not None
            else UserView(record, None, None)
            for record in records
        )

    def _expire(self, correlation_id: str | None) -> None:
        expire_overdue(self._invitations, self._audit_trail, self._clock(), correlation_id)
