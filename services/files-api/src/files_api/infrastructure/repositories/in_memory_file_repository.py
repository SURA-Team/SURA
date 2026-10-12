"""Repositorio em memoria dos registros de arquivo, para testes e ambiente local."""

from __future__ import annotations

from datetime import datetime

from files_api.domain.file import FileLink, FileRecord, FileStatus

_LinkKey = tuple[str, str, str]


class InMemoryFileRepository:
    """Guarda os registros de arquivo e os vinculos em dicionarios."""

    def __init__(self, records: list[FileRecord] | None = None) -> None:
        self._records: dict[str, FileRecord] = {}
        self._links: dict[_LinkKey, FileLink] = {}
        for record in records or []:
            self.save(record)

    def save(self, record: FileRecord) -> None:
        self._records[record.file_id] = record

    def get_by_id(self, file_id: str) -> FileRecord | None:
        return self._records.get(file_id)

    def add_link(self, link: FileLink) -> None:
        self._links.setdefault((link.file_id, link.resource_type, link.resource_id), link)

    def remove_link(self, file_id: str, resource_type: str, resource_id: str) -> bool:
        return self._links.pop((file_id, resource_type, resource_id), None) is not None

    def has_links(self, file_id: str) -> bool:
        return any(key[0] == file_id for key in self._links)

    def list_orphans(self, unlinked_before: datetime) -> list[FileRecord]:
        return [
            record
            for record in self._records.values()
            if record.status is not FileStatus.REMOVED
            and record.unlinked_at < unlinked_before
            and not self.has_links(record.file_id)
        ]
