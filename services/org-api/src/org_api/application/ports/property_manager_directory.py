"""Port da busca dos candidatos a responsavel de propriedade no Servico de Usuarios."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol


class PropertyManagerDirectoryUnavailableError(Exception):
    """O Servico de Usuarios nao respondeu a busca dos candidatos a responsavel."""


@dataclass(frozen=True, slots=True)
class PropertyManager:
    """Usuario que pode ser responsavel de propriedade (`Manager` do contrato)."""

    id: str
    name: str
    phone: str | None = None
    email: str | None = None
    # Vinculo oficial vigente, do Servico de Usuarios; nao vai na resposta (SPEC-013,
    # research D10).
    property_id: str | None = None
    job_title_id: str | None = None
    # Nomes do cargo e da propriedade do vinculo, resolvidos em Estrutura Organizacional.
    job_title_name: str | None = None
    link_property_name: str | None = None


class PropertyManagerDirectory(Protocol):
    """Consulta a `listPropertyManagerCandidates`, do Servico de Usuarios (TASK-ORG-020, D1).

    Os responsaveis sao usuarios, cujos dados pertencem ao Servico de Usuarios (ADR-001 e
    ADR-016); nada e replicado no banco de Estrutura Organizacional.
    """

    def search(
        self, query: str | None, limit: int, property_id: str | None = None
    ) -> Sequence[PropertyManager]:
        """Devolve ate `limit` candidatos que casam com `query`, na ordem do servico.

        Com `property_id`, entra tambem quem tem `structures.properties.manage` so com o
        escopo `property` e vinculo nessa propriedade (SPEC-020, D7).

        Lanca PropertyManagerDirectoryUnavailableError quando a busca nao pode ser feita.
        """
        ...
