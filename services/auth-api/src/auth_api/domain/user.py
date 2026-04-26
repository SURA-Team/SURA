"""Modelos de domínio usados pelo RF-A01.

Este arquivo concentra a representação mínima do usuário autenticável no auth-api.
Ele existe para deixar explícitos os atributos que o fluxo de login precisa
conhecer nesta etapa: identificação, hash de senha e status de autenticação.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class UserStatus(str, Enum):
    """Estados de autenticação relevantes para o RF-A01.

    O serviço de autenticação só permite login para usuários com status `ACTIVE`.
    Os demais estados existem para que a regra de negócio fique expressa no
    domínio, em vez de ficar dispersa em strings soltas pelo código.
    """

    ACTIVE = "ATIVO"
    INACTIVE = "INATIVO"
    BLOCKED = "BLOQUEADO"


@dataclass(frozen=True, slots=True)
class User:
    """Representa o usuário mínimo necessário para o fluxo de login.

    A modelagem foi mantida enxuta porque o objetivo desta tarefa é testar a
    autenticação por e-mail e senha. Os campos presentes aqui são os que o
    `AuthService` realmente precisa para validar credenciais e montar a resposta
    de sucesso.
    """

    user_id: str
    email: str
    password_hash: str
    status: UserStatus = UserStatus.ACTIVE
    roles: tuple[str, ...] = field(default_factory=tuple)
