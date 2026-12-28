"""Port de contagem de colaboradores com vinculo ativo nas propriedades."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol


class CollaboratorCountUnavailableError(Exception):
    """O Servico de Usuarios nao respondeu a contagem de colaboradores."""


@dataclass(frozen=True, slots=True)
class PropertyLinkCount:
    """Colaboradores com vinculo ativo e convites pendentes de uma propriedade (SPEC-010)."""

    collaborators_count: int
    pending_invitations_count: int


class CollaboratorCounter(Protocol):
    """Consulta ao Servico de Usuarios, dono dos vinculos (ADR-016)."""

    def count_active_collaborators(self, property_ids: Sequence[str]) -> Mapping[str, int]:
        """Devolve a contagem de cada propriedade informada, para exibicao.

        Pode vir do cache de vida curta. Lanca CollaboratorCountUnavailableError quando a
        contagem nao pode ser obtida.
        """
        ...

    def count_property_links(
        self, property_ids: Sequence[str]
    ) -> Mapping[str, PropertyLinkCount]:
        """Colaboradores e convites pendentes de cada propriedade, lidos na hora.

        Uma decisao que bloqueia escrita, como a inativacao, usa esta leitura, sem cache; o
        resultado novo ainda atualiza o cache da contagem exibida. Lanca
        CollaboratorCountUnavailableError quando a contagem nao pode ser obtida.
        """
        ...
