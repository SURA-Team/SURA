"""Alcance do escopo `property` (ADR-007, secao "Avaliacao do escopo nas operacoes").

O unico escopo das permissoes `structures.*` e `property` (SPEC-020, pesquisa D2): o
alcance e a propriedade do vinculo oficial de quem faz a requisicao, obtido no Servico de
Usuarios. A concessao sem escopo, por qualquer perfil, prevalece.

O alcance e calculado a cada requisicao e nao e gravado.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from enum import Enum

from org_api.domain.permissions import SCOPE_PROPERTY


class HistoryTarget(Enum):
    """Registro cujo historico e consultado com `structures.history.read` (ADR-035)."""

    PROPERTY = "property"
    PROPERTY_SECTOR = "propertySector"
    SECTOR = "sector"
    JOB_TITLE = "jobTitle"


@dataclass(frozen=True, slots=True)
class PropertyReach:
    """Alcance de quem faz a requisicao para uma permissao `structures.*`.

    Restrito, `property_id` e a propriedade do vinculo oficial; nulo quando a pessoa nao
    tem vinculo, e entao o alcance nao cobre nada (a aplicacao responde 403, FR-011).
    """

    unrestricted: bool
    property_id: str | None = None

    @classmethod
    def everything(cls) -> PropertyReach:
        return cls(unrestricted=True)

    def covers(self, property_id: str) -> bool:
        if self.unrestricted:
            return True

        return self.property_id is not None and property_id == self.property_id

    def covers_history(self, target: HistoryTarget, property_id: str | None = None) -> bool:
        """Historico da propriedade e do setor na propriedade: so a propria propriedade.

        O setor e o cargo nao pertencem a uma so propriedade (ADR-017), entao o historico
        deles so fica com a concessao sem escopo (decisao de Eduardo Kipper de 2026-11-24,
        SPEC-020, FR-009).
        """

        if self.unrestricted:
            return True
        if target in (HistoryTarget.SECTOR, HistoryTarget.JOB_TITLE) or property_id is None:
            return False

        return self.covers(property_id)


def needs_official_link(granted_scopes: Collection[str | None]) -> bool:
    """Se o alcance depende do vinculo: so concessoes com escopo `property`.

    Quem tem a permissao sem escopo, como o `admin`, nao gera a consulta do vinculo
    (pesquisa, D1).
    """

    return None not in granted_scopes and SCOPE_PROPERTY in granted_scopes


def reach_of(
    granted_scopes: Collection[str | None], link_property_id: str | None
) -> PropertyReach | None:
    """Monta o alcance a partir dos escopos concedidos (`Principal.scopes_of`).

    Devolve `None` quando a permissao nao foi concedida, nem sem escopo nem com
    `property`.
    """

    if None in granted_scopes:
        return PropertyReach.everything()
    if SCOPE_PROPERTY not in granted_scopes:
        return None

    return PropertyReach(unrestricted=False, property_id=link_property_id)
