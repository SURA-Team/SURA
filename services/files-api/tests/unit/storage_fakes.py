"""Armazenamento e assinador em memoria para os testes de aplicacao."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime

from files_api.application.ports.upload_url_signer import SignedUrl
from files_api.domain.file import (
    READ_URL_TTL,
    FileContentType,
    FilePurpose,
    FileRecord,
    FileStatus,
    NewFile,
)


@dataclass
class InMemoryObjectStorage:
    objects: dict[str, tuple[bytes, str]] = field(default_factory=dict)
    fail_on_delete: set[str] = field(default_factory=set)
    deleted: list[str] = field(default_factory=list)

    def read(self, storage_key: str) -> bytes | None:
        stored = self.objects.get(storage_key)
        return stored[0] if stored is not None else None

    def exists(self, storage_key: str) -> bool:
        return storage_key in self.objects

    def write(self, storage_key: str, content: bytes, content_type: str) -> None:
        self.objects[storage_key] = (content, content_type)

    def delete(self, storage_key: str) -> None:
        if storage_key in self.fail_on_delete:
            raise ConnectionError("armazenamento indisponivel")
        self.objects.pop(storage_key, None)
        self.deleted.append(storage_key)


@dataclass
class RecordingReadSigner:
    signed_at: datetime
    calls: list[str] = field(default_factory=list)

    def sign_read(self, storage_key: str) -> SignedUrl:
        self.calls.append(storage_key)
        return SignedUrl(
            url=f"https://s3/{storage_key}?leitura",
            expires_at=self.signed_at + READ_URL_TTL,
        )


@dataclass
class RecordingUsers:
    """Servico de Usuarios em memoria: guarda o que foi consultado."""

    names: dict[str, str] = field(default_factory=dict)
    calls: list[tuple[list[str], str | None]] = field(default_factory=list)

    def names_by_id(self, user_ids: Sequence[str], correlation_id: str | None) -> dict[str, str]:
        self.calls.append((list(user_ids), correlation_id))
        return {user_id: self.names[user_id] for user_id in user_ids if user_id in self.names}


def file_record(
    file_id: str = "file-1",
    content_type: FileContentType = FileContentType.JPEG,
    status: FileStatus = FileStatus.QUARANTINED,
    created_at: datetime = datetime(2026, 10, 10, 12, 0, tzinfo=UTC),
    purpose: FilePurpose = FilePurpose.GENERAL,
) -> FileRecord:
    record = FileRecord.create(
        file_id=file_id,
        data=NewFile(
            content_type=content_type, size_bytes=2_000_000, purpose=purpose, name="foto"
        ),
        uploaded_by_id="user-1",
        now=created_at,
    )
    return replace(record, status=status)
