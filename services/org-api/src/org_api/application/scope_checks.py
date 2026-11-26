"""Alcance do escopo nas operacoes de Estrutura Organizacional (ADR-007, SPEC-020).

Fica na aplicacao, e nao no dominio, para o dominio nao depender dos erros HTTP 403 e 503.
"""

from __future__ import annotations

from org_api.application.errors import DependencyUnavailableError, PermissionDeniedError
from org_api.application.ports.official_link import (
    OfficialLinkReader,
    OfficialLinkUnavailableError,
)
from org_api.domain.permissions import Principal
from org_api.domain.scope import PropertyReach, needs_official_link, reach_of


def resolve_property_reach(
    principal: Principal, permission: str, links: OfficialLinkReader | None
) -> PropertyReach:
    """Alcance de quem faz a requisicao para a permissao.

    - com a permissao sem escopo: alcance irrestrito, sem consultar o Servico de Usuarios;
    - sem a permissao, nem sem escopo nem com `property`: 403;
    - so com `property`: consulta o vinculo em `getUserOfficialLink`; sem vinculo, 403
      (FR-011); com a consulta indisponivel, 503 (FR-005, fail closed).
    """

    granted = principal.scopes_of(permission)
    if not needs_official_link(granted):
        reach = reach_of(granted, None)
        if reach is None:
            raise PermissionDeniedError(permission)
        return reach

    if principal.user_id is None:
        raise PermissionDeniedError(permission)
    if links is None:
        raise DependencyUnavailableError

    try:
        link = links.official_link(principal.user_id)
    except OfficialLinkUnavailableError as exc:
        raise DependencyUnavailableError from exc

    if link is None:
        raise PermissionDeniedError(permission)

    return PropertyReach(unrestricted=False, property_id=link.property_id)
