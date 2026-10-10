"""Repositorio em memoria dos registros de arquivo, para testes e ambiente local."""

from __future__ import annotations

from files_api.domain.file import FileRecord


class InMemoryFileRepository:
    """Guarda os registros de arquivo em dicionario."""

    def __init__(self, records: list[FileRecord] | None = None) -> None:
        self._records: dict[str, FileRecord] = {}
        for record in records or []:
            self.save(record)

    def save(self, record: FileRecord) -> None:
        self._records[record.file_id] = record

    def get_by_id(self, file_id: str) -> FileRecord | None:
        return self._records.get(file_id)
