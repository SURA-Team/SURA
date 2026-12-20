"""Port da estrutura ativa de Estrutura Organizacional (SPEC-019, T011; research D4 e D9).

Uma chamada a `getActiveStructureTree` traz as propriedades, os setores de cada tipo, os
cargos de cada setor e o superior de cada cargo, so os ativos. O Servico de Usuarios corta a
arvore pelo alcance de quem consulta (`domain/structure_options.py`); cada servico continua
dono dos proprios dados (ADR-001).
"""

from __future__ import annotations

from typing import Protocol

# O mesmo erro das demais leituras de Estrutura Organizacional, ja tratado como 503
# `SERVICE_UNAVAILABLE` em `api/errors.py`: sem opcoes parciais (research D9).
from users_api.application.ports.invitation import StructureUnavailableError
from users_api.domain.structure_options import ActiveStructure

__all__ = ["ActiveStructureReader", "StructureUnavailableError"]


class ActiveStructureReader(Protocol):
    def active_structure(self, correlation_id: str | None) -> ActiveStructure:
        """A estrutura ativa inteira. Lanca StructureUnavailableError."""
        ...
