"""Port de persistencia dos registros de arquivo."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from files_api.domain.file import FileLink, FileRecord


class FileRepository(Protocol):
    """Persistencia dos registros de arquivo no banco do servico (ADR-001)."""

    def save(self, record: FileRecord) -> None: ...

    def get_by_id(self, file_id: str) -> FileRecord | None: ...

    def add_link(self, link: FileLink) -> None:
        """Grava o vinculo; repetir o mesmo vinculo nao cria outro."""
        ...

    def remove_link(self, file_id: str, resource_type: str, resource_id: str) -> bool:
        """Remove o vinculo e indica se ele existia."""
        ...

    def has_links(self, file_id: str) -> bool: ...

    def list_orphans(self, unlinked_before: datetime) -> list[FileRecord]:
        """Arquivos nao removidos, sem vinculo e com `unlinked_at` antes do instante dado.

        O limite e exclusivo: o ADR-015 remove o que ficou sem vinculo por *mais* de
        24 horas.
        """
        ...
