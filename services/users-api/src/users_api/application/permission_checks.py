"""Verificacao de permissao compartilhada pelos casos de uso (ADR-007, ADR-019).

Fica na aplicacao, e nao no `Principal`, para o dominio nao depender do erro HTTP 403.
"""

from __future__ import annotations

from users_api.application.errors import PermissionDeniedError
from users_api.application.ports.official_link import OfficialLinkRepository
from users_api.domain.permissions import Principal
from users_api.domain.scope import Reach, reach_of


def require_unrestricted(principal: Principal, permission: str) -> None:
    """Recusa com `PermissionDeniedError` quem nao tem a permissao sem escopo."""

    if not principal.has_unrestricted(permission):
        raise PermissionDeniedError(permission)


def resolve_reach(
    principal: Principal, permission: str, links: OfficialLinkRepository
) -> Reach:
    """Alcance de quem faz a requisicao para a permissao (ADR-007, SPEC-020).

    - sem a permissao, nem sem escopo nem com escopo avaliado: 403;
    - com a permissao sem escopo: alcance irrestrito, sem ler o vinculo;
    - so com escopo e sem vinculo oficial: 403, e nao uma lista vazia (FR-011);
    - so com escopo e com vinculo: o alcance do vinculo.
    """

    granted = principal.scopes_of(permission)
    if None in granted:
        return Reach.everything()

    reach = reach_of(granted, None)
    if reach is None:
        raise PermissionDeniedError(permission)

    found = links.find(principal.user_id) if principal.user_id is not None else None
    link = found.link if found is not None else None
    if link is None:
        raise PermissionDeniedError(permission)

    return Reach(unrestricted=False, link=link, scopes=reach.scopes)
