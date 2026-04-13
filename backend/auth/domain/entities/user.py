"""User entity used by the authentication domain."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class UserStatus(str, Enum):
    ACTIVE = "ATIVO"
    INACTIVE = "INATIVO"
    BLOCKED = "BLOQUEADO"


@dataclass(frozen=True, slots=True)
class User:
    user_id: str
    email: str
    password_hash: str
    status: UserStatus = UserStatus.ACTIVE
    roles: tuple[str, ...] = field(default_factory=tuple)
