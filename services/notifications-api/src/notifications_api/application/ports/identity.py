"""Porta da identidade de quem chama as operacoes publicas (D2).

As operacoes publicas nao exigem permissao, so autenticacao: a porta devolve o usuario
do access token, validado pela Auth API.
"""

from __future__ import annotations

from typing import Protocol


class AccessTokenRejectedError(Exception):
    """Access token ausente, invalido, expirado ou revogado (HTTP 401)."""


class PasswordChangeRequiredError(Exception):
    """A sessao usa a senha temporaria do convite e a troca ainda nao foi feita (ADR-026)."""


class IdentityUnavailableError(Exception):
    """A identidade nao pode ser conferida por indisponibilidade da Auth API (HTTP 503)."""


class Identity(Protocol):
    def authenticate(self, access_token: str, correlation_id: str | None) -> str:
        """Usuario do token aceito pela Auth API; recusa com as excecoes acima."""
        ...
