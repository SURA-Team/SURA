"""Caso de uso de criacao do registro do arquivo (TASK-ARQ-001)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import pytest

from files_api.application.errors import PermissionDeniedError
from files_api.application.file_service import FileService
from files_api.application.ports.permission_resolver import AccessTokenRejectedError
from files_api.application.ports.upload_url_signer import SignedUrl
from files_api.domain.file import FileContentType, FilePurpose, FileStatus, NewFile
from files_api.domain.permissions import (
    FILES_CREATE,
    FILES_READ,
    GrantedPermission,
    Principal,
)
from files_api.infrastructure.repositories import InMemoryFileRepository

NOW = datetime(2026, 10, 10, 12, 0, tzinfo=UTC)


@dataclass
class RecordingSigner:
    calls: list[tuple[str, str, int]] = field(default_factory=list)
    fail: bool = False

    def sign_upload(self, storage_key: str, content_type: str, size_bytes: int) -> SignedUrl:
        self.calls.append((storage_key, content_type, size_bytes))
        if self.fail:
            raise RuntimeError("assinatura indisponivel")
        return SignedUrl(url=f"https://s3/{storage_key}", expires_at=NOW + timedelta(minutes=10))


def _service(
    repository: InMemoryFileRepository,
    signer: RecordingSigner,
) -> FileService:
    return FileService(
        repository=repository,
        upload_url_signer=signer,
        file_id_factory=lambda: "file-1",
        clock=lambda: NOW,
    )


def _principal(user_id: str | None = "user-1", *codes: str) -> Principal:
    return Principal(
        user_id=user_id,
        permissions=tuple(GrantedPermission(code) for code in codes or (FILES_CREATE,)),
    )


HEIC = NewFile(
    content_type=FileContentType.HEIC,
    size_bytes=3_000_000,
    purpose=FilePurpose.PROFILE_PHOTO,
    name="foto.heic",
)


def test_CriaRegistroEmQuarentenaEAssinaComTipoETamanhoDeclarados() -> None:
    repository = InMemoryFileRepository()
    signer = RecordingSigner()

    view = _service(repository, signer).create(_principal(), HEIC)

    assert signer.calls == [("file-1", "image/heic", 3_000_000)]
    assert view.upload_url.url == "https://s3/file-1"
    assert view.record == repository.get_by_id("file-1")
    assert view.record.status is FileStatus.QUARANTINED
    assert view.record.uploaded_by_id == "user-1"
    assert view.record.uploaded_at == NOW
    assert view.record.storage_key == "file-1"
    assert view.record.purpose is FilePurpose.PROFILE_PHOTO
    assert view.record.name == "foto.heic"


def test_SemPermissaoDeCriacaoRecusaSemAssinarNemGravar() -> None:
    repository = InMemoryFileRepository()
    signer = RecordingSigner()

    with pytest.raises(PermissionDeniedError) as error:
        _service(repository, signer).create(_principal("user-1", FILES_READ), HEIC)

    assert error.value.required_permission == FILES_CREATE
    assert signer.calls == []
    assert repository.get_by_id("file-1") is None


def test_PermissaoCondicionalNaoAutoriza() -> None:
    principal = Principal(
        user_id="user-1",
        permissions=(GrantedPermission(FILES_CREATE, scope="self"),),
    )

    with pytest.raises(PermissionDeniedError):
        _service(InMemoryFileRepository(), RecordingSigner()).create(principal, HEIC)


def test_TokenSemResponsavelERecusado() -> None:
    repository = InMemoryFileRepository()

    with pytest.raises(AccessTokenRejectedError):
        _service(repository, RecordingSigner()).create(_principal(None), HEIC)

    assert repository.get_by_id("file-1") is None


def test_FalhaNaAssinaturaNaoDeixaRegistroGravado() -> None:
    repository = InMemoryFileRepository()

    with pytest.raises(RuntimeError):
        _service(repository, RecordingSigner(fail=True)).create(_principal(), HEIC)

    assert repository.get_by_id("file-1") is None
