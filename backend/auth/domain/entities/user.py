"""Entidades do domínio de autenticação.

O arquivo define o usuário mínimo necessário para o RF-A01: identidade,
hash de senha, status de autenticação e papéis associados.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class UserStatus(str, Enum):
    """Status relevantes para a decisão de autenticação do usuário."""

    ACTIVE = "ATIVO"
    INACTIVE = "INATIVO"
    BLOCKED = "BLOQUEADO"


@dataclass(frozen=True, slots=True)
class User:
    """Representa o usuário autenticável dentro do domínio `auth`.

    A entidade permanece enxuta porque o fluxo coberto nesta tarefa precisa
    apenas dos dados necessários para validar credenciais e emitir resposta.
    """

    user_id: str
    email: str
    password_hash: str
    status: UserStatus = UserStatus.ACTIVE
    roles: tuple[str, ...] = field(default_factory=tuple)
