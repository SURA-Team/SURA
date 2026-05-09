"""Resumo: contrato de emissao e validacao de tokens usado pela autenticacao."""

from __future__ import annotations

from typing import Protocol

from auth_api.domain.entities.user import User


class TokenServicePort(Protocol):
    """Porta de emissão de tokens usada pelo caso de uso de autenticação."""

    def generate_access_token(self, user: User) -> str: ...

    def generate_refresh_token(self, user: User) -> str: ...

    def validate_refresh_token(self, refresh_token: str) -> User | None: ...
