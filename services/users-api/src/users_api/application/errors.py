"""Erros dos casos de uso do users-api."""

from __future__ import annotations


class UserNotFoundError(Exception):
    """O usuario consultado nao existe."""


class PermissionDeniedError(Exception):
    """Quem chama nao tem a permissao exigida pela operacao (ADR-019)."""

    def __init__(self, required_permission: str) -> None:
        super().__init__(required_permission)
        self.required_permission = required_permission
