"""Porta de resolucao das permissoes efetivas do usuario autenticado."""

from __future__ import annotations

from typing import Protocol

from tasks_api.domain.permissions import Principal


class AccessTokenRejectedError(Exception):
    """Access token ausente, invalido, expirado ou revogado (HTTP 401)."""


class PasswordChangeRequiredError(Exception):
    """A sessao usa a senha temporaria do convite e a troca ainda nao foi feita (ADR-026)."""


class PermissionResolutionUnavailableError(Exception):
    """A permissao nao pode ser resolvida por indisponibilidade de dependencia (HTTP 503)."""


class PermissionResolver(Protocol):
    """Resolve as permissoes do usuario consultando a Auth API (ADR-007, D3)."""

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal: ...
