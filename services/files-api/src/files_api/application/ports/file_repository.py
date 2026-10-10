"""Port de persistencia dos registros de arquivo."""

from __future__ import annotations

from typing import Protocol

from files_api.domain.file import FileRecord


class FileRepository(Protocol):
    """Persistencia dos registros de arquivo no banco do servico (ADR-001)."""

    def save(self, record: FileRecord) -> None: ...

    def get_by_id(self, file_id: str) -> FileRecord | None: ...
