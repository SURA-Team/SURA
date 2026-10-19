"""Erros dos casos de uso do users-api."""

from __future__ import annotations


class UserNotFoundError(Exception):
    """O usuario consultado nao existe."""


class UserInvalidStateError(Exception):
    """A situacao do usuario nao permite a operacao."""


class InvalidCatalogError(Exception):
    """O catalogo de permissoes recebido e invalido."""

    def __init__(self, field: str) -> None:
        super().__init__(field)
        self.field = field


class AuthorizationCacheUnavailableError(Exception):
    """A Auth API nao confirmou a invalidacao do cache de autorizacao."""


class PermissionDeniedError(Exception):
    """Quem chama nao tem a permissao exigida pela operacao (ADR-019)."""

    def __init__(self, required_permission: str) -> None:
        super().__init__(required_permission)
        self.required_permission = required_permission
