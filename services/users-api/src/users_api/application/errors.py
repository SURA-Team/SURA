"""Erros dos casos de uso do users-api."""

from __future__ import annotations


class UserNotFoundError(Exception):
    """O usuario consultado nao existe."""


class UserInvalidStateError(Exception):
    """A situacao do usuario nao permite a operacao."""


class UserAlreadyInactiveError(Exception):
    """O usuario ja esta inativo, com a revogacao das sessoes confirmada."""


class AdminMinimumError(Exception):
    """A operacao deixaria menos de dois usuarios ativos com o `admin` (ADR-030)."""


class SessionRevocationUnavailableError(Exception):
    """A Auth API nao confirmou a revogacao das sessoes; o resultado e desconhecido."""


class RoleIsProtectedError(Exception):
    """O `admin` nao pode ser vinculado a cargo (ADR-030)."""


class InvalidFieldError(Exception):
    """Um campo da entrada nao passa na validacao de negocio; responde VALIDATION_ERROR."""

    def __init__(self, field: str) -> None:
        super().__init__(field)
        self.field = field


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
