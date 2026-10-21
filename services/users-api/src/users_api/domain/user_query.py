"""Consulta de usuarios: detalhe e listagem (FEAT-USER-004, FEAT-USER-008, TASK-USER-006)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from users_api.domain.invitation import Inviter
from users_api.domain.user import UserStatus

# Situacoes em que o `User` do contrato traz `invitation`.
INVITATION_STATUSES = frozenset(
    {UserStatus.INVITED, UserStatus.INVITATION_EXPIRED, UserStatus.INVITATION_CANCELLED}
)


@dataclass(frozen=True, slots=True)
class OfficialLinkIds:
    """Identificadores do vinculo oficial guardados no servico (ADR-001)."""

    property_id: str
    sector_id: str
    job_title_id: str


@dataclass(frozen=True, slots=True)
class UserRecord:
    """Usuario guardado no servico, sem os nomes, que vem de Estrutura Organizacional."""

    user_id: str
    email: str
    status: UserStatus
    created_at: datetime
    first_name: str | None
    last_name: str | None
    admission_date: date | None
    # Nulo sem vinculo, como o administrador inicial, e no inativo, porque a inativacao
    # encerra o vinculo (RN-USER-82).
    link: OfficialLinkIds | None
    inviter: Inviter | None
    # Ultimo envio concluido do convite; nulos se nenhum foi concluido.
    sent_at: datetime | None
    expires_at: datetime | None
