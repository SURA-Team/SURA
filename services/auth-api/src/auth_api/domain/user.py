"""Modelos de dominio usados pelo auth-api."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class UserStatus(str, Enum):
    """Estados de autenticacao relevantes para o fluxo de login."""

    ACTIVE = "ATIVO"
    INACTIVE = "INATIVO"
    BLOCKED = "BLOQUEADO"


@dataclass(frozen=True, slots=True)
class User:
    """Representa o usuario minimo necessario para o fluxo de autenticacao."""

    user_id: str
    email: str
    password_hash: str
    status: UserStatus = UserStatus.ACTIVE
    roles: tuple[str, ...] = field(default_factory=tuple)
