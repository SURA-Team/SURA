"""Porta do gestor organizacional em Estrutura Organizacional (D11).

`resolveOrganizationalManager` devolve o gestor do setor na propriedade (`sector`) ou o
da propriedade (`property`), ou nenhum, pelo `RN-ORG-113` a `RN-ORG-116`. `user_id` e de quem
se procura o gestor: o principal do setor nao e gestor de si mesmo (DEC-093).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class ManagerResolution:
    manager_id: str | None
    source: str | None


class OrganizationalManagers(Protocol):
    """Indisponivel: `DependencyUnavailableError`; a reconciliacao encerra a passagem."""

    def resolve(
        self,
        property_id: str,
        sector_id: str | None,
        user_id: str | None,
        correlation_id: str | None,
    ) -> ManagerResolution: ...
