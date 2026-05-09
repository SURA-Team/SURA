"""Resumo: contrato de consulta de usuarios usado pelo caso de uso de login."""

from __future__ import annotations

from typing import Protocol

from auth_api.domain.entities.user import User


class UserRepositoryPort(Protocol):
    """Porta de leitura de usuário usada pelo caso de uso de login."""

    def get_by_email(self, email: str) -> User | None: ...
