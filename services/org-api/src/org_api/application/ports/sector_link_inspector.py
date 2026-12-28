"""Port de consulta aos vinculos do setor, para a inativacao (ADR-052; SPEC-010, D4 e D9)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class SectorBlockingLinks:
    """Vinculos do setor.

    `property_types` sao os tipos de propriedade vinculados ao setor (ADR-017), o unico
    impedimento da inativacao. As contagens sao de usuarios com vinculo oficial e de
    convites pendentes, em todas as propriedades, e dos cargos da lista do setor, ativos ou
    inativos, que a inativacao retira (D8); nenhuma bloqueia.
    """

    property_types: tuple[str, ...] = ()
    linked_users_count: int = 0
    pending_invitations_count: int = 0
    job_titles_count: int = 0

    @property
    def blocks_inactivation(self) -> bool:
        return bool(self.property_types)


class SectorLinkInspector(Protocol):
    """Informa os vinculos de um setor.

    Lanca StructureLinkCountUnavailableError quando o Servico de Usuarios nao responde.
    """

    def find_blocking_links(self, sector_id: str) -> SectorBlockingLinks: ...
