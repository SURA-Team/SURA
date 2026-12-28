"""Port das consultas da Auth API ao Servico de Usuarios (TASK-AUTH-029, ADR-025)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class UserIdentity:
    """Identificador, e-mail e situacao do usuario, como o Servico de Usuarios os devolve.

    `status` segue o `UserStatus` do contrato de Usuarios (`active`, `inactive`...); a
    traducao para a situacao da Auth API e da TASK-AUTH-030.
    """

    user_id: str
    email: str
    status: str


class UserDirectoryUnavailableError(Exception):
    """O Servico de Usuarios nao respondeu de forma utilizavel; nada foi confirmado."""


class UserDirectory(Protocol):
    """Consultas sincronas, sem cache, ao Servico de Usuarios (ADR-025)."""

    def find_by_email(
        self,
        email: str,
        correlation_id: str | None = None,
    ) -> UserIdentity | None: ...

    def get_by_id(
        self,
        user_id: str,
        correlation_id: str | None = None,
    ) -> UserIdentity | None: ...
