"""Repositorio em memoria dos registros de arquivo, para testes e ambiente local."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
from datetime import datetime
from typing import TYPE_CHECKING

from files_api.application.ports.file_repository import (
    BatchFile,
    FilePage,
    FileSearch,
    FileSortBy,
    FolderFilter,
    UploaderPage,
)
from files_api.application.ports.visibility import VisibilityScope
from files_api.domain.file import FileLink, FilePurpose, FileRecord, FileStatus

if TYPE_CHECKING:
    from files_api.infrastructure.repositories.in_memory_folder_repository import (
        InMemoryFolderRepository,
    )

_LinkKey = tuple[str, str, str]


class InMemoryFileRepository:
    """Guarda os registros de arquivo e os vinculos em dicionarios.

    Roda numa unica thread: as operacoes que no banco usam bloqueio de registro
    aqui sao naturalmente atomicas.
    """

    def __init__(self, records: list[FileRecord] | None = None) -> None:
        self._records: dict[str, FileRecord] = {}
        self._links: dict[_LinkKey, FileLink] = {}
        self._folders: InMemoryFolderRepository | None = None
        for record in records or []:
            self.save(record)

    def attach_folders(self, folders: InMemoryFolderRepository) -> None:
        """Liga as pastas, para a busca aplicar a regra de acesso (SPEC-002)."""

        self._folders = folders

    def all_records(self) -> list[FileRecord]:
        return list(self._records.values())

    def save(self, record: FileRecord) -> None:
        self._records[record.file_id] = record

    def get_by_id(self, file_id: str) -> FileRecord | None:
        return self._records.get(file_id)

    def search(self, query: FileSearch) -> FilePage:
        matches = _sorted(
            [
                record
                for record in self._records.values()
                if _matches(record, query) and self._visible(record, query)
            ],
            query,
        )

        return FilePage(
            items=tuple(matches[query.offset : query.offset + query.limit]),
            total_items=len(matches),
        )

    def get_batch(self, file_ids: Sequence[str], link_type: str) -> dict[str, BatchFile]:
        linked = {
            file_id for file_id, resource_type, _ in self._links if resource_type == link_type
        }
        return {
            file_id: BatchFile(record=self._records[file_id], linked=file_id in linked)
            for file_id in file_ids
            if file_id in self._records
        }

    def list_uploaders(
        self,
        status: FileStatus,
        purpose: FilePurpose,
        offset: int,
        limit: int,
        visibility: VisibilityScope | None = None,
    ) -> UploaderPage:
        latest: dict[str, datetime] = {}
        for record in self._records.values():
            if (
                record.status is status
                and record.purpose is purpose
                and self._in_scope(record, visibility)
            ):
                user_id = record.uploaded_by_id
                latest[user_id] = max(latest.get(user_id, record.uploaded_at), record.uploaded_at)
        # A ordenacao e estavel: o identificador so decide o empate.
        ordered = sorted(sorted(latest), key=lambda user_id: latest[user_id], reverse=True)

        return UploaderPage(
            user_ids=tuple(ordered[offset : offset + limit]), total_items=len(ordered)
        )

    def add_link(self, link: FileLink) -> bool:
        record = self._records.get(link.file_id)
        if record is None or record.status is FileStatus.REMOVED:
            return False
        self._links.setdefault((link.file_id, link.resource_type, link.resource_id), link)
        return True

    def remove_link(
        self,
        file_id: str,
        resource_type: str,
        resource_id: str,
        unlinked_at: datetime,
    ) -> bool:
        if self._links.pop((file_id, resource_type, resource_id), None) is None:
            return False
        record = self._records.get(file_id)
        if record is not None:
            self._records[file_id] = replace(
                record, unlinked_at=unlinked_at, updated_at=unlinked_at
            )
        return True

    def has_links(self, file_id: str) -> bool:
        return any(key[0] == file_id for key in self._links)

    def list_orphans(self, unlinked_before: datetime) -> list[FileRecord]:
        return [
            record
            for record in self._records.values()
            if self._is_orphan(record, unlinked_before)
        ]

    def list_awaiting_verification(self) -> list[FileRecord]:
        return [record for record in self._records.values() if record.awaiting_verification]

    def list_scan_expired(self, requested_before: datetime) -> list[FileRecord]:
        return [
            record
            for record in self._records.values()
            if record.awaiting_scan_result
            and record.scan_requested_at is not None
            and record.scan_requested_at < requested_before
        ]

    def transition(
        self,
        file_id: str,
        decide: Callable[[FileRecord], FileRecord | None],
    ) -> FileRecord | None:
        record = self._records.get(file_id)
        if record is None:
            return None
        updated = decide(record)
        if updated is None:
            return None
        self._records[file_id] = updated
        return updated

    def remove_orphan(
        self,
        file_id: str,
        unlinked_before: datetime,
        removed_at: datetime,
        delete_content: Callable[[str], None],
    ) -> bool:
        record = self._records.get(file_id)
        if record is None or not self._is_orphan(record, unlinked_before):
            return False
        delete_content(record.storage_key)
        self._records[file_id] = record.removed(removed_at)
        return True

    def _visible(self, record: FileRecord, query: FileSearch) -> bool:
        if query.folder_filter is FolderFilter.WITHOUT_FOLDER and record.folder_id is not None:
            return False
        if query.folder_filter is FolderFilter.IN_FOLDER and record.folder_id != query.folder_id:
            return False
        return self._in_scope(record, query.visibility)

    def _in_scope(self, record: FileRecord, visibility: VisibilityScope | None) -> bool:
        if record.folder_id is None:
            return True
        if self._folders is None:
            return False
        return self._folders.file_visible(record, visibility)

    def _is_orphan(self, record: FileRecord, unlinked_before: datetime) -> bool:
        return record.is_orphan(unlinked_before, self.has_links(record.file_id))


def _matches(record: FileRecord, query: FileSearch) -> bool:
    if record.status is not query.status or record.purpose in query.excluded_purposes:
        return False
    if query.search_text is not None and (
        record.name is None or query.search_text.lower() not in record.name.lower()
    ):
        return False
    if query.content_type is not None and record.content_type is not query.content_type:
        return False
    if query.uploaded_by_id is not None and record.uploaded_by_id != query.uploaded_by_id:
        return False
    if query.uploaded_from is not None and record.uploaded_at < query.uploaded_from:
        return False
    return query.uploaded_to is None or record.uploaded_at < query.uploaded_to


def _sorted(records: list[FileRecord], query: FileSearch) -> list[FileRecord]:
    """Mesma ordem do repositorio SQL: empate pelo identificador e sem nome por ultimo."""

    if query.sort_by is FileSortBy.UPLOADED_AT:
        return sorted(
            records,
            key=lambda record: (record.uploaded_at, record.file_id),
            reverse=query.descending,
        )

    named = sorted(
        (record for record in records if record.name is not None),
        key=lambda record: (record.name.lower(), record.file_id),
        reverse=query.descending,
    )
    unnamed = sorted(
        (record for record in records if record.name is None),
        key=lambda record: record.file_id,
        reverse=query.descending,
    )
    return named + unnamed
