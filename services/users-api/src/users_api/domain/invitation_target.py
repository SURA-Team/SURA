"""Alvo de contagem e de cancelamento de convites (SPEC-010, D3 e D4; data-model.md, `Alvo`).

Estrutura Organizacional informa o alcance de uma inativacao ou de uma retirada por este
filtro. A contagem e o cancelamento em lote usam o mesmo alvo, para o numero informado antes
da operacao ser o dos convites que ela cancela.
"""

from __future__ import annotations

from dataclasses import dataclass

from users_api.domain.invitation import PENDING_INVITATION_STATUSES
from users_api.domain.user import COLLABORATOR_STATUSES, UserStatus
from users_api.domain.user_query import OfficialLinkIds

# Limite do contrato de Usuarios (`PendingInvitationTarget.propertyIds`).
MAX_TARGET_PROPERTY_IDS = 1000


@dataclass(frozen=True, slots=True)
class InvitationTarget:
    """Filtro pelo vinculo oficial, com pelo menos um campo.

    Um usuario entra no alvo quando o vinculo dele corresponde a todos os campos
    informados. No convite pendente, o vinculo e o indicado no convite.
    """

    property_ids: frozenset[str] | None = None
    sector_id: str | None = None
    job_title_id: str | None = None

    def __post_init__(self) -> None:
        if self.property_ids is None and self.sector_id is None and self.job_title_id is None:
            raise ValueError("O alvo precisa de propriedades, setor ou cargo.")
        if self.property_ids is not None and not (
            1 <= len(self.property_ids) <= MAX_TARGET_PROPERTY_IDS
        ):
            raise ValueError(f"O alvo aceita de 1 a {MAX_TARGET_PROPERTY_IDS} propriedades.")

    def matches(self, link: OfficialLinkIds) -> bool:
        """Se o vinculo corresponde a todos os campos informados."""

        return (
            (self.property_ids is None or link.property_id in self.property_ids)
            and (self.sector_id is None or link.sector_id == self.sector_id)
            and (self.job_title_id is None or link.job_title_id == self.job_title_id)
        )

    def covers_invitation(self, status: UserStatus, link: OfficialLinkIds) -> bool:
        """Se o usuario e um convite pendente do alvo (`invited` ou `invitation_expired`)."""

        return status in PENDING_INVITATION_STATUSES and self.matches(link)

    def covers_collaborator(self, status: UserStatus, link: OfficialLinkIds) -> bool:
        """Se o usuario e um colaborador do alvo (`active`, `registration_pending` ou
        `blocked`)."""

        return status in COLLABORATOR_STATUSES and self.matches(link)
