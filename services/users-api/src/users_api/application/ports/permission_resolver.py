"""Port de resolucao das permissoes de quem chama (ADR-007)."""

from __future__ import annotations

from typing import Protocol

from users_api.domain.permissions import Principal


class AccessTokenRejectedError(Exception):
    """Access token ausente, ou recusado pela Auth API."""


class PasswordChangeRequiredError(Exception):
    """A sessao usa a senha temporaria do convite e a troca ainda nao foi feita (ADR-026)."""


class PermissionResolutionUnavailableError(Exception):
    """A permissao nao pode ser resolvida por indisponibilidade da Auth API."""


class PermissionResolver(Protocol):
    def resolve(self, access_token: str, correlation_id: str | None) -> Principal: ...
