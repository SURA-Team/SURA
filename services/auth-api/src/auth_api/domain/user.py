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
    """Representa o usuario minimo necessario para o fluxo de autenticacao.

    E-mail e situacao vem do Servico de Usuarios; hash e papeis, da credencial local
    (ADR-025, TASK-AUTH-030).
    """

    user_id: str
    email: str
    # Nulo enquanto o convidado so tem a senha temporaria (TASK-AUTH-037).
    password_hash: str | None
    status: UserStatus = UserStatus.ACTIVE
    roles: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True, slots=True)
class UserCredential:
    """O que a Auth API guarda do usuario: o hash da senha e, temporariamente, os papeis.

    Os papeis ficam ate a entrega que os substituir pela resolucao no Servico de Usuarios
    (ADR-007, TASK-AUTH-030).
    """

    user_id: str
    password_hash: str | None
    roles: tuple[str, ...] = field(default_factory=tuple)
