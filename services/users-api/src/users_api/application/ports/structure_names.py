"""Port dos nomes de propriedades e cargos em Estrutura Organizacional (SPEC-013, research D10).

`lookupPropertiesByIds` e `lookupJobTitlesByIds` dao o nome da propriedade e do cargo do
vinculo de cada responsavel que fica no 409 `USER_IS_PRIMARY_PROPERTY_MANAGER`. Cada servico
resolve o nome do que e dono: o vinculo e do Servico de Usuarios, e propriedade e cargo, de
Estrutura Organizacional (principio III).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol


class StructureNamesUnavailableError(Exception):
    """Estrutura Organizacional nao respondeu a consulta; os nomes ficam de fora."""


class StructureNames(Protocol):
    def property_names(
        self, property_ids: Sequence[str], correlation_id: str | None
    ) -> dict[str, str]:
        """Nome de cada propriedade encontrada, em qualquer situacao; as demais ficam de
        fora. Lanca StructureNamesUnavailableError."""
        ...

    def job_title_names(
        self, job_title_ids: Sequence[str], correlation_id: str | None
    ) -> dict[str, str]:
        """Nome de cada cargo encontrado, em qualquer situacao; os demais ficam de fora.
        Lanca StructureNamesUnavailableError."""
        ...
