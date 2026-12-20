"""Porta do diretorio de colaboradores do Servico de Usuarios (D5 e D10).

O tasks-api nao guarda nome, foto nem cargo: consulta `lookupUserDirectory` e
`listUserDirectory`. Indisponivel: `DependencyUnavailableError` (HTTP 503).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

LOOKUP_MAX_IDS = 100
ACTIVE_STATUS = "active"


@dataclass(frozen=True, slots=True)
class DirectoryEntry:
    """`UserDirectoryEntry` do contrato de Usuarios: nunca e-mail, telefone ou CPF."""

    id: str
    status: str
    name: str | None = None
    photo_file_id: str | None = None
    property_id: str | None = None
    sector_id: str | None = None
    job_title_id: str | None = None

    @property
    def active(self) -> bool:
        return self.status == ACTIVE_STATUS


@dataclass(frozen=True, slots=True)
class DirectoryPage:
    items: tuple[DirectoryEntry, ...]
    page: int
    page_size: int
    total_items: int
    total_pages: int


class UserDirectory(Protocol):
    def lookup(self, ids: Sequence[str], correlation_id: str | None) -> list[DirectoryEntry]:
        """De 1 a `LOOKUP_MAX_IDS` identificadores; os inexistentes nao voltam."""
        ...

    def list_by_property(
        self,
        property_id: str,
        *,
        search: str | None,
        page: int,
        page_size: int,
        correlation_id: str | None,
    ) -> DirectoryPage:
        """Ativos cujo vinculo oficial vigente e da propriedade."""
        ...

    def list_in_sectors(
        self,
        property_id: str,
        sector_ids: Sequence[str],
        correlation_id: str | None,
    ) -> list[DirectoryEntry]:
        """Todos os ativos dos setores da propriedade, pelo vinculo oficial vigente, para a
        equipe do gestor (SPEC-038, D3); as paginas sao lidas ate o fim."""
        ...
