"""Opcoes de propriedade, setor e cargo do filtro, do convite e da transferencia (SPEC-019).

`getUserFilterOptions` (T035), `getInvitationOptions` (T027) e `getUserTransferOptions`
(T042) leem a estrutura ativa numa so chamada a Estrutura Organizacional e a cortam pelo
alcance de quem consulta (`domain/structure_options.py`). Estrutura fora do ar vira 503, sem
opcoes parciais (research D9).

A transferencia repete antes, na mesma ordem, as recusas de `transferUser` que nao dependem
do destino (data-model.md, secao 6; research D8), com as travas de
`user_transfer_service.py`.
"""

from __future__ import annotations

from dataclasses import dataclass

from users_api.application.errors import (
    PermissionDeniedError,
    UserAlreadyInactiveError,
    UserInvalidStateError,
    UserNotFoundError,
)
from users_api.application.permission_checks import resolve_reach
from users_api.application.ports.active_structure import ActiveStructureReader
from users_api.application.ports.invitation import StructureDirectory
from users_api.application.ports.official_link import OfficialLinkRepository
from users_api.application.ports.transfer import JobTitleHierarchy, TransferRepository
from users_api.application.user_transfer_service import (
    require_admin_lock,
    require_lower_subject,
)
from users_api.domain.invitation import NamedRef, OfficialLinkNames
from users_api.domain.permissions import (
    INVITATIONS_CREATE,
    USERS_READ,
    USERS_TRANSFER,
    Principal,
)
from users_api.domain.structure_options import (
    ActiveStructure,
    StructureOptions,
    build_structure_options,
)
from users_api.domain.transfer import TRANSFERABLE_STATUSES
from users_api.domain.user import UserStatus
from users_api.domain.user_query import OfficialLinkIds


@dataclass(frozen=True, slots=True)
class TransferOptions:
    """`TransferOptions` do contrato: as opcoes e o vinculo atual do transferido."""

    options: StructureOptions
    current_link: OfficialLinkNames | None


class StructureOptionsQueries:
    def __init__(
        self,
        structure: ActiveStructureReader,
        links: OfficialLinkRepository,
        transfers: TransferRepository,
        hierarchy: JobTitleHierarchy,
        names: StructureDirectory,
    ) -> None:
        self._structure = structure
        self._links = links
        self._transfers = transfers
        self._hierarchy = hierarchy
        self._names = names

    def filter_options(self, principal: Principal, correlation_id: str | None) -> StructureOptions:
        """Filtro da lista de usuarios: todos os cargos do setor no alcance (FR-006)."""

        reach = resolve_reach(principal, USERS_READ, self._links)
        tree = self._structure.active_structure(correlation_id)

        return build_structure_options(tree, reach, restrict_job_titles=False)

    def invitation_options(
        self, principal: Principal, correlation_id: str | None
    ) -> StructureOptions:
        """Convite: com escopo, so os cargos inferiores ao de quem convida (ADR-030)."""

        reach = resolve_reach(principal, INVITATIONS_CREATE, self._links)
        tree = self._structure.active_structure(correlation_id)

        return build_structure_options(tree, reach, restrict_job_titles=True)

    def transfer_options(
        self,
        principal: Principal,
        user_id: str,
        access_token: str,
        correlation_id: str | None,
    ) -> TransferOptions:
        """Destinos da transferencia, depois das recusas de data-model.md, secao 6."""

        # 1. Permissao, com ou sem escopo; so com escopo e sem vinculo oficial, 403.
        reach = resolve_reach(principal, USERS_TRANSFER, self._links)

        # 2. Inexistente: 404 sem escopo; 403 com escopo, como `getUser` (DEC-016 q1).
        subject = self._transfers.subject(user_id)
        if subject is None:
            if reach.unrestricted:
                raise UserNotFoundError
            raise PermissionDeniedError(USERS_TRANSFER)

        # 3. Situacao.
        if subject.status == UserStatus.INACTIVE:
            raise UserAlreadyInactiveError
        if subject.status not in TRANSFERABLE_STATUSES:
            raise UserInvalidStateError

        # 4 e 5. Travas do `admin` e do cargo inferior (ADR-030), as mesmas de `transferUser`.
        requester = self._transfers.requester(principal.user_id)
        require_admin_lock(requester, subject)
        require_lower_subject(self._hierarchy, requester, subject, access_token, correlation_id)

        # 6. Com escopo, a origem no alcance.
        if not reach.unrestricted and not reach.covers(subject.link):
            raise PermissionDeniedError(USERS_TRANSFER)

        # 7. Estrutura ativa (503 se indisponivel) e corte.
        tree = self._structure.active_structure(correlation_id)

        return TransferOptions(
            options=build_structure_options(tree, reach, restrict_job_titles=True),
            current_link=self._current_link(subject.link, tree, access_token, correlation_id),
        )

    def _current_link(
        self,
        link: OfficialLinkIds | None,
        tree: ActiveStructure,
        access_token: str,
        correlation_id: str | None,
    ) -> OfficialLinkNames | None:
        """Nomes da estrutura ativa; com algum registro inativado, a consulta de `getUser`."""

        if link is None:
            return None

        properties = {item.id: item.name for item in tree.properties}
        sectors = {item.id: item.name for item in tree.sectors}
        job_titles = {item.id: item.name for item in tree.job_titles}
        if (
            link.property_id in properties
            and link.sector_id in sectors
            and link.job_title_id in job_titles
        ):
            return OfficialLinkNames(
                property=NamedRef(link.property_id, properties[link.property_id]),
                sector=NamedRef(link.sector_id, sectors[link.sector_id]),
                job_title=NamedRef(link.job_title_id, job_titles[link.job_title_id]),
            )

        names = self._names.names(
            [link.property_id],
            [link.sector_id],
            [link.job_title_id],
            access_token,
            correlation_id,
        )
        return names.link(link.property_id, link.sector_id, link.job_title_id)
