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
    # Situacao como o Servico de Usuarios a devolve, sem a traducao de `status`: separa o
    # convidado do reativado, ambos sem senha definitiva, na redefinicao de senha (ADR-056,
    # item 5). Nula fora do diretorio.
    directory_status: str | None = None


def normalize_role_codes(roles: tuple[str, ...] | list[str]) -> tuple[str, ...]:
    """Normaliza os codigos de perfil para o vocabulario do ADR-013 (TASK-AUTH-026).

    Os codigos sao uma lista aberta: nenhum e validado contra lista fixa, e um codigo
    desconhecido pela Auth API passa adiante. A Auth API garante apenas minusculas, sem
    espacos nas pontas, sem codigo vazio e sem repeticao, preservando a ordem da fonte.
    """

    normalized: list[str] = []

    for role in roles:
        code = role.strip().lower()

        if code and code not in normalized:
            normalized.append(code)

    return tuple(normalized)


@dataclass(frozen=True, slots=True)
class UserCredential:
    """O que a Auth API guarda do usuario: o hash da senha e, temporariamente, os papeis.

    Os papeis ficam ate a entrega que os substituir pela resolucao no Servico de Usuarios
    (ADR-007, TASK-AUTH-030).
    """

    user_id: str
    password_hash: str | None
    roles: tuple[str, ...] = field(default_factory=tuple)
