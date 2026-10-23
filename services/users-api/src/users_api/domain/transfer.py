"""Transferencia de usuario de propriedade ou de setor (TASK-USER-017, FEAT-USER-005).

O vinculo oficial so muda pela transferencia (ADR-016). Ela e imediata: o vinculo
anterior e encerrado e guardado no historico, e o novo passa a valer na resposta.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from users_api.domain.authorization import ADMIN_ROLE_CODE, PermissionScope
from users_api.domain.user import COLLABORATOR_STATUSES
from users_api.domain.user_query import OfficialLinkIds

# Transfere-se quem tem vinculo de colaborador. A inativacao encerra o vinculo
# (`USER_ALREADY_INACTIVE`); as situacoes de convite respondem `USER_INVALID_STATE`
# (decisao de Eduardo Kipper de 2026-10-23).
TRANSFERABLE_STATUSES = COLLABORATOR_STATUSES

# Escopos que `users.users.transfer` aceita, alem da concessao sem escopo (ADR-030).
TRANSFER_SCOPES = frozenset({PermissionScope.PROPERTY.value, PermissionScope.SECTOR.value})


@dataclass(frozen=True, slots=True)
class TransferRequest:
    """`TransferInput`: destino completo e, so na troca de cargo, a lista final de perfis."""

    property_id: str
    sector_id: str
    job_title_id: str
    roles: tuple[str, ...] | None

    @property
    def target(self) -> OfficialLinkIds:
        return OfficialLinkIds(self.property_id, self.sector_id, self.job_title_id)


@dataclass(frozen=True, slots=True)
class TransferSubject:
    """Quem e transferido, como esta antes da transferencia."""

    user_id: str
    status: str
    # Nulo para quem ainda nao tem vinculo oficial, como o administrador inicial.
    link: OfficialLinkIds | None
    roles: frozenset[str]

    @property
    def is_admin(self) -> bool:
        return ADMIN_ROLE_CODE in self.roles


@dataclass(frozen=True, slots=True)
class Requester:
    """Quem transfere: o vinculo oficial e se tem o `admin`, para as travas do ADR-030."""

    link: OfficialLinkIds | None
    is_admin: bool


@dataclass(frozen=True, slots=True)
class TransferResult:
    """O que a transferencia gravou, para a auditoria."""

    previous_link: OfficialLinkIds | None
    previous_roles: frozenset[str]
    roles: frozenset[str]
    ended_at: datetime

    @property
    def roles_changed(self) -> bool:
        return self.roles != self.previous_roles


def in_scope(scope: str, requester: OfficialLinkIds, target: OfficialLinkIds) -> bool:
    """Destino dentro da propria propriedade (`property`) ou do proprio setor (`sector`).

    O setor e identificado pelo par propriedade e setor do vinculo, porque o mesmo setor
    existe em varias propriedades (ADR-017), por decisao de Eduardo Kipper de 2026-10-23.
    """

    if scope == PermissionScope.PROPERTY.value:
        return target.property_id == requester.property_id
    if scope == PermissionScope.SECTOR.value:
        return (
            target.property_id == requester.property_id
            and target.sector_id == requester.sector_id
        )

    return False
