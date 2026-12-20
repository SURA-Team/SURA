"""Port dos cargos distintos de quem tem vinculo oficial em cada propriedade (TASK-ORG-010).

Os vinculos pertencem ao Servico de Usuarios (ADR-016), que entrega os cargos em
`listPropertyJobTitles` do contrato de Usuarios (TASK-USER-012). A situacao do cargo e de
Estrutura Organizacional (ADR-020), que retira os inativos e conta o restante.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Protocol


class PropertyJobTitlesUnavailableError(Exception):
    """O Servico de Usuarios nao respondeu os cargos por propriedade."""


class PropertyJobTitlesReader(Protocol):
    def job_title_ids_by_property(
        self, property_ids: Sequence[str]
    ) -> Mapping[str, tuple[str, ...]]:
        """Os `jobTitleId` distintos de cada propriedade informada, em uma unica consulta.

        Lanca PropertyJobTitlesUnavailableError quando os cargos nao podem ser obtidos.
        """
        ...
