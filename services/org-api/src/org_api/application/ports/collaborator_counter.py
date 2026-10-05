"""Port de contagem de colaboradores com vinculo ativo em uma propriedade."""

from __future__ import annotations

from typing import Protocol


class CollaboratorCountUnavailableError(Exception):
    """O Servico de Usuarios nao respondeu a contagem de colaboradores."""


class CollaboratorCounter(Protocol):
    """Consulta ao Servico de Usuarios, dono dos vinculos (ADR-016)."""

    def count_active_collaborators(self, property_id: str) -> int: ...
