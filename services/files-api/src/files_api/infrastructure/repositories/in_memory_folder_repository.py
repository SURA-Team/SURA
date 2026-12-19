"""Repositorio em memoria das pastas, concessoes, emergencias e historico (SPEC-002).

Usa o `AccessEvaluator` como regra de visibilidade: e a referencia que o predicado SQL
precisa reproduzir (pesquisa, R4). Divide os arquivos com o `InMemoryFileRepository`,
para a busca e a exclusao enxergarem o mesmo estado.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from datetime import datetime

from sura_common.notifications import NotificationEvent

from files_api.application.errors import (
    AccessGrantAlreadyExistsError,
    EmergencyAccessAlreadyOpenError,
    FolderNameAlreadyExistsError,
)
from files_api.application.ports.folder_repository import (
    DecideAccessMode,
    FileAccessModeChange,
    FolderDeletion,
    FolderListItem,
    FolderListQuery,
    FolderPage,
)
from files_api.application.ports.visibility import VisibilityScope
from files_api.domain.access import AccessEvaluator, AccessGrant
from files_api.domain.emergency_access import EmergencyAccess
from files_api.domain.file import FileRecord, FileStatus
from files_api.domain.folder import Folder, FolderHistoryEntry, folder_name_key
from files_api.infrastructure.repositories.in_memory_file_repository import (
    InMemoryFileRepository,
)


class InMemoryFolderRepository:
    def __init__(self, files: InMemoryFileRepository | None = None) -> None:
        self.files = files or InMemoryFileRepository()
        self.files.attach_folders(self)
        self._folders: dict[str, Folder] = {}
        self._grants: dict[str, AccessGrant] = {}
        self._emergencies: dict[str, EmergencyAccess] = {}
        # Pedidos de aviso gravados com a abertura (no PostgreSQL, `notification_outbox`).
        self.notifications: list[NotificationEvent] = []
        self._history: list[FolderHistoryEntry] = []

    # --- Pastas ---

    def get_folder(self, folder_id: str) -> Folder | None:
        folder = self._folders.get(folder_id)
        return folder if folder is not None and not folder.is_deleted else None

    def list_subfolder_ids(self, folder_id: str) -> frozenset[str]:
        found: set[str] = set()
        level = {folder_id}
        while level:
            level = {
                child.folder_id
                for child in self._folders.values()
                if child.parent_id in level and not child.is_deleted
            } - found
            found |= level
        return frozenset(found)

    def list_folders(self, query: FolderListQuery) -> FolderPage:
        items: list[FolderListItem] = []
        locked_roots = query.include_locked_roots and query.parent_id is None
        for folder in self._folders.values():
            if folder.is_deleted:
                continue
            visible = self.folder_visible(folder, query.scope)
            if not visible and not (locked_roots and folder.parent_id is None):
                continue
            if query.search_text is not None and (
                query.search_text.lower() not in folder.name.lower()
            ):
                continue
            if query.parent_id is not None:
                if folder.parent_id == query.parent_id:
                    items.append(FolderListItem(folder))
                continue
            if folder.parent_id is None:
                items.append(FolderListItem(folder, content_locked=not visible))
                continue
            parent = self.get_folder(folder.parent_id)
            if parent is None or not self.folder_visible(parent, query.scope):
                items.append(FolderListItem(folder, shared_without_parent=True))

        items.sort(key=lambda item: (folder_name_key(item.folder.name), item.folder.folder_id))
        return FolderPage(
            items=tuple(items[query.offset : query.offset + query.limit]),
            total_items=len(items),
        )

    def create_folder(self, folder: Folder, history: FolderHistoryEntry) -> None:
        self._ensure_unique_name(folder)
        self._folders[folder.folder_id] = folder
        self._history.append(history)

    def rename_folder(self, folder: Folder, history: FolderHistoryEntry) -> None:
        self._ensure_unique_name(folder)
        self._folders[folder.folder_id] = folder
        self._history.append(history)

    def delete_folder(
        self,
        folder_id: str,
        deleted_by_id: str,
        now: datetime,
        history: FolderHistoryEntry,
    ) -> FolderDeletion:
        folder = self.get_folder(folder_id)
        if folder is None:
            return FolderDeletion(deleted=False)
        has_subfolders = any(
            child.parent_id == folder_id and not child.is_deleted
            for child in self._folders.values()
        )
        has_files = any(
            record.folder_id == folder_id and record.status is not FileStatus.REMOVED
            for record in self.files.all_records()
        )
        if has_subfolders or has_files:
            return FolderDeletion(
                deleted=False, has_files=has_files, has_subfolders=has_subfolders
            )

        self._folders[folder_id] = folder.deleted(deleted_by_id, now)
        revoked = []
        for grant in self._not_revoked(folder_id=folder_id):
            updated = grant.revoked(deleted_by_id, now)
            self._grants[grant.grant_id] = updated
            revoked.append(updated)
        self._history.append(history)
        return FolderDeletion(deleted=True, revoked_grants=tuple(revoked))

    def save_file_in_folder(self, record: FileRecord) -> bool:
        if record.folder_id is None or self.get_folder(record.folder_id) is None:
            return False
        self.files.save(record)
        return True

    # --- Concessoes ---

    def list_grants(
        self,
        folder_id: str | None = None,
        file_id: str | None = None,
    ) -> tuple[AccessGrant, ...]:
        return tuple(self._not_revoked(folder_id=folder_id, file_id=file_id))

    def get_grant(self, grant_id: str) -> AccessGrant | None:
        return self._grants.get(grant_id)

    def add_grant(
        self,
        grant: AccessGrant,
        history: FolderHistoryEntry | None,
        now: datetime,
    ) -> None:
        for existing in self._not_revoked(folder_id=grant.folder_id, file_id=grant.file_id):
            if existing.target() == grant.target() and not existing.is_expired(now):
                raise AccessGrantAlreadyExistsError
        self._grants[grant.grant_id] = grant
        if history is not None:
            self._history.append(history)

    def revoke_grant(self, grant: AccessGrant, history: FolderHistoryEntry | None) -> bool:
        current = self._grants.get(grant.grant_id)
        if current is None or current.revoked_at is not None:
            return False
        self._grants[grant.grant_id] = grant
        if history is not None:
            self._history.append(history)
        return True

    def change_file_access_mode(
        self,
        file_id: str,
        decide: DecideAccessMode,
    ) -> FileAccessModeChange | None:
        record = self.files.get_by_id(file_id)
        if record is None or record.folder_id is None:
            return None
        change = decide(
            record,
            self.list_grants(folder_id=record.folder_id),
            self.list_grants(file_id=file_id),
        )
        if change is None:
            return None
        self.files.save(change.record)
        for grant in change.added:
            self._grants[grant.grant_id] = grant
        for grant in change.revoked:
            self._grants[grant.grant_id] = grant
        if change.history is not None:
            self._history.append(change.history)
        return change

    # --- Emergencia ---

    def list_active_emergencies(
        self,
        opened_by_id: str,
        now: datetime,
    ) -> tuple[EmergencyAccess, ...]:
        return tuple(
            access
            for access in self._emergencies.values()
            if access.opened_by_id == opened_by_id and access.is_active(now)
        )

    def open_emergency(
        self,
        access: EmergencyAccess,
        notifications: Sequence[NotificationEvent] = (),
    ) -> None:
        for existing in self._emergencies.values():
            if (
                existing.folder_id == access.folder_id
                and existing.opened_by_id == access.opened_by_id
                and existing.is_active(access.opened_at)
            ):
                raise EmergencyAccessAlreadyOpenError(existing.emergency_id)
        self._emergencies[access.emergency_id] = access
        self.notifications.extend(notifications)

    def get_emergency(self, emergency_id: str) -> EmergencyAccess | None:
        return self._emergencies.get(emergency_id)

    # --- Rotina do fim e do vencimento ---

    def pending_grant_expirations(self, now: datetime) -> tuple[AccessGrant, ...]:
        return tuple(
            grant
            for grant in self._grants.values()
            if grant.revoked_at is None
            and grant.is_expired(now)
            and grant.expiry_recorded_at is None
        )

    def pending_emergency_ends(self, now: datetime) -> tuple[EmergencyAccess, ...]:
        return tuple(
            access
            for access in self._emergencies.values()
            if not access.is_active(now) and access.end_recorded_at is None
        )

    def mark_grant_expiry_recorded(self, grant_id: str, now: datetime) -> bool:
        grant = self._grants.get(grant_id)
        if grant is None or grant.expiry_recorded_at is not None:
            return False
        self._grants[grant_id] = grant.expiry_recorded(now)
        return True

    def mark_emergency_end_recorded(self, emergency_id: str, now: datetime) -> bool:
        access = self._emergencies.get(emergency_id)
        if access is None or access.end_recorded_at is not None:
            return False
        self._emergencies[emergency_id] = access.end_recorded(now)
        return True

    # --- Historico (ADR-029) ---

    def list_history(self, folder_id: str) -> tuple[FolderHistoryEntry, ...]:
        return tuple(entry for entry in self._history if entry.folder_id == folder_id)

    # --- Visibilidade pela regra do avaliador ---

    def folder_visible(self, folder: Folder, scope: VisibilityScope) -> bool:
        evaluator = self._evaluator(scope)
        return evaluator.folder(
            scope.context, folder, self._not_revoked(folder_id=folder.folder_id)
        ).allowed

    def file_visible(self, record: FileRecord, scope: VisibilityScope | None) -> bool:
        if record.folder_id is None:
            return True
        folder = self.get_folder(record.folder_id)
        if folder is None or scope is None:
            return False
        return (
            self._evaluator(scope)
            .file(
                scope.context,
                folder,
                record,
                self._not_revoked(folder_id=folder.folder_id),
                self._not_revoked(file_id=record.file_id),
            )
            .allowed
        )

    def _evaluator(self, scope: VisibilityScope) -> AccessEvaluator:
        emergencies = tuple(self._emergencies.values())
        return AccessEvaluator(
            now=scope.now,
            emergency_accesses=emergencies,
            emergency_subfolders={
                folder_id: self.list_subfolder_ids(folder_id)
                for folder_id in {access.folder_id for access in emergencies}
            },
        )

    def _not_revoked(
        self,
        folder_id: str | None = None,
        file_id: str | None = None,
    ) -> list[AccessGrant]:
        grants = [
            grant
            for grant in self._grants.values()
            if grant.revoked_at is None
            and (folder_id is None or grant.folder_id == folder_id)
            and (file_id is None or grant.file_id == file_id)
            and (folder_id is not None or file_id is not None)
        ]
        return sorted(grants, key=lambda grant: (grant.granted_at, grant.grant_id))

    def _ensure_unique_name(self, folder: Folder) -> None:
        key = folder_name_key(folder.name)
        for other in self._folders.values():
            if other.folder_id == folder.folder_id or other.is_deleted:
                continue
            if folder_name_key(other.name) != key or other.parent_id != folder.parent_id:
                continue
            if folder.parent_id is None and other.owner != folder.owner:
                continue
            raise FolderNameAlreadyExistsError

    # Atalho dos testes: grava o estado sem as regras (como uma linha ja no banco).
    def seed(
        self,
        folders: tuple[Folder, ...] = (),
        grants: tuple[AccessGrant, ...] = (),
        emergencies: tuple[EmergencyAccess, ...] = (),
    ) -> None:
        for folder in folders:
            self._folders[folder.folder_id] = folder
        for grant in grants:
            self._grants[grant.grant_id] = replace(grant)
        for access in emergencies:
            self._emergencies[access.emergency_id] = access
