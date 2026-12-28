"""Detalhe e listagem de usuarios (TASK-USER-006, FEAT-USER-004, FEAT-USER-008).

Toda consulta exige `users.users.read` e, antes de tudo, detecta os convites vencidos,
como as operacoes de convite (TASK-USER-005). Com a permissao so com escopo, a consulta
fica no alcance do vinculo oficial de quem consulta (ADR-007, SPEC-020): sem vinculo, 403;
o inativo fica fora de qualquer escopo; o identificador inexistente tambem responde 403,
para a resposta nao revelar se o usuario existe (DEC-016, q1).

Os nomes do vinculo oficial e o gestor vem de Estrutura Organizacional no momento da
consulta, uma vez por identificador distinto; sem Estrutura, 503 (decisao de 2026-10-21).
O gestor e o responsavel da propriedade do vinculo (RN-ORG-115).

PENDENTE: o responsavel do Setor x Propriedade (RN-ORG-114), que o contrato de Estrutura
ainda nao expoe; e CPF, endereco e documentos, que ainda nao existem no servico.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime

from users_api.application.errors import PermissionDeniedError, UserNotFoundError
from users_api.application.invitation_service import expire_overdue
from users_api.application.permission_checks import resolve_reach
from users_api.application.ports.audit_trail import AuditTrail
from users_api.application.ports.invitation import (
    InvitationRepository,
    StructureDirectory,
)
from users_api.application.ports.official_link import OfficialLinkRepository
from users_api.application.ports.user_directory import UserDirectory
from users_api.domain.invitation import NamedRef, OfficialLinkNames
from users_api.domain.permissions import PERSONAL_DATA_READ, USERS_READ, Principal
from users_api.domain.user_query import UserRecord, UserSearch


@dataclass(frozen=True, slots=True)
class UserView:
    """O usuario com os nomes do vinculo e o gestor, resolvidos em Estrutura."""

    record: UserRecord
    link: OfficialLinkNames | None
    # Nulo sem vinculo ou quando a propriedade nao tem responsavel.
    manager: NamedRef | None


@dataclass(frozen=True, slots=True)
class UserListResult:
    items: tuple[UserView, ...]
    page: int
    page_size: int
    total_items: int
    total_pages: int


class UserQueries:
    def __init__(
        self,
        users: UserDirectory,
        invitations: InvitationRepository,
        structure: StructureDirectory,
        audit_trail: AuditTrail,
        links: OfficialLinkRepository,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._users = users
        self._invitations = invitations
        self._structure = structure
        self._audit_trail = audit_trail
        self._links = links
        self._clock = clock or (lambda: datetime.now(UTC))

    def get(
        self,
        principal: Principal,
        user_id: str,
        access_token: str,
        correlation_id: str | None,
    ) -> UserView:
        """Detalhe; o usuario inativo tambem e consultado."""

        reach = resolve_reach(principal, USERS_READ, self._links)
        self._expire(correlation_id)

        record = self._users.get(user_id)
        if not reach.unrestricted and (record is None or not reach.covers(record.link)):
            # Inexistente, fora do alcance ou inativo, sem vinculo (D3 e D5).
            raise PermissionDeniedError(USERS_READ)
        if record is None:
            raise UserNotFoundError
        [view] = self._present((record,), access_token, correlation_id)

        return view

    def list(
        self,
        principal: Principal,
        search: UserSearch,
        page: int,
        page_size: int,
        access_token: str,
        correlation_id: str | None,
    ) -> UserListResult:
        """Pagina de usuarios. Pagina alem da ultima devolve a ultima, como o parametro
        `page` do contrato. O texto so e procurado no e-mail para quem tem
        `users.personalData.read` (ADR-055, item 5)."""

        reach = resolve_reach(principal, USERS_READ, self._links)
        self._expire(correlation_id)
        search = replace(search, search_email=principal.has_unrestricted(PERSONAL_DATA_READ))
        if not reach.unrestricted:
            search = replace(search, reach=reach)

        effective_page = page
        result = self._users.list(search, (page - 1) * page_size, page_size)
        total_pages = math.ceil(result.total_items / page_size)
        if total_pages and page > total_pages:
            effective_page = total_pages
            result = self._users.list(search, (total_pages - 1) * page_size, page_size)

        return UserListResult(
            items=self._present(result.items, access_token, correlation_id),
            page=effective_page,
            page_size=page_size,
            total_items=result.total_items,
            total_pages=total_pages,
        )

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
