"""Verificacao de permissao compartilhada pelos casos de uso (ADR-007, ADR-019).

Fica na aplicacao, e nao no `Principal`, para o dominio nao depender do erro HTTP 403.
"""

from __future__ import annotations

from users_api.application.errors import PermissionDeniedError
from users_api.domain.permissions import Principal


def require_unrestricted(principal: Principal, permission: str) -> None:
    """Recusa com `PermissionDeniedError` quem nao tem a permissao sem escopo."""

    if not principal.has_unrestricted(permission):
        raise PermissionDeniedError(permission)
