"""Identidade do usuario consultada pela Auth API (ADR-025)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class UserStatus(StrEnum):
    """`UserStatus` do contrato de Usuarios."""

    INVITED = "invited"
    REGISTRATION_PENDING = "registration_pending"
    ACTIVE = "active"
    INVITATION_EXPIRED = "invitation_expired"
    INVITATION_CANCELLED = "invitation_cancelled"
    INACTIVE = "inactive"
    BLOCKED = "blocked"


@dataclass(frozen=True, slots=True)
class UserIdentity:
    """Identificador, e-mail e situacao. Nunca inclui senha ou hash (ADR-025)."""

    user_id: str
    email: str
    status: UserStatus
