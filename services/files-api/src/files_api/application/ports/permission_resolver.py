"""Port de resolucao das permissoes efetivas do usuario autenticado."""

from __future__ import annotations

from typing import Protocol

from files_api.domain.permissions import Principal


class AccessTokenRejectedError(Exception):
    """A Auth API recusou o access token: ausente, invalido, expirado ou revogado."""


class PasswordChangeRequiredError(Exception):
    """A sessao usa a senha temporaria do convite e a troca ainda nao foi feita (ADR-026)."""


class PermissionResolutionUnavailableError(Exception):
    """A permissao nao pode ser resolvida por indisponibilidade de dependencia."""


class PermissionResolver(Protocol):
    """Resolve as permissoes do usuario consultando a Auth API (ADR-007)."""

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal: ...
