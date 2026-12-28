"""Nova URL de escrita para o mesmo registro (SPEC-001, R2; T062)."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta

import pytest
from storage_fakes import file_record

from files_api.application.errors import (
    FileUploadClosedError,
    PermissionDeniedError,
    StoredFileNotFoundError,
)
from files_api.application.file_service import FileService
from files_api.application.ports.upload_url_signer import SignedUrl
from files_api.domain.file import FileContentType, FilePurpose, FileRecord, FileStatus
from files_api.domain.permissions import (
    FILES_CHAT_ATTACHMENTS_CREATE,
    FILES_CREATE,
    FILES_READ,
    GrantedPermission,
    Principal,
)
from files_api.infrastructure.repositories import InMemoryFileRepository

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)


@dataclass
class RecordingSigner:
    calls: list[tuple[str, str, int]] = field(default_factory=list)

    def sign_upload(self, storage_key: str, content_type: str, size_bytes: int) -> SignedUrl:
        self.calls.append((storage_key, content_type, size_bytes))
        return SignedUrl(
            url=f"https://s3/{storage_key}?{len(self.calls)}",
            expires_at=NOW + timedelta(minutes=10),
        )


def _service(*records: FileRecord) -> tuple[FileService, RecordingSigner, InMemoryFileRepository]:
    signer = RecordingSigner()
    repository = InMemoryFileRepository(list(records))
    return FileService(repository=repository, upload_url_signer=signer), signer, repository


def _principal(user_id: str | None = "user-1", *codes: str) -> Principal:
    return Principal(
        user_id=user_id,
        permissions=tuple(GrantedPermission(code) for code in codes or (FILES_CREATE,)),
    )


def test_AssinaDeNovoComOTipoEOTamanhoDoRegistroSemMudaLo() -> None:
    # `file_record` cria o arquivo como enviado por "user-1".
    record = file_record(content_type=FileContentType.PDF)
    service, signer, repository = _service(record)

    view = service.renew_upload_url(_principal(), "file-1")

    assert signer.calls == [("file-1", "application/pdf", 2_000_000)]
    assert view.record == record
    assert view.upload_url.url == "https://s3/file-1?1"
    assert repository.get_by_id("file-1") == record


@pytest.mark.parametrize(
    "closed",
    [
        replace(file_record(), scan_requested_at=NOW),
        file_record(status=FileStatus.RELEASED),
        file_record(status=FileStatus.REMOVED),
    ],
    ids=["verificacao-pedida", "liberado", "removido"],
)
def test_EnvioEncerradoNaoAssina(closed: FileRecord) -> None:
    service, signer, _ = _service(closed)

    with pytest.raises(FileUploadClosedError):
        service.renew_upload_url(_principal(), "file-1")

    assert signer.calls == []


@pytest.mark.parametrize("user_id", ["user-2", None])
def test_SoQuemCriouRenova(user_id: str | None) -> None:
    service, signer, _ = _service(file_record())

    with pytest.raises(PermissionDeniedError) as error:
        service.renew_upload_url(_principal(user_id), "file-1")

    assert error.value.required_permission == FILES_CREATE
    assert signer.calls == []


def test_AnexoDoChatExigeAPermissaoDoAnexo() -> None:
    service, signer, _ = _service(file_record(purpose=FilePurpose.CHAT_ATTACHMENT))

    with pytest.raises(PermissionDeniedError) as error:
        service.renew_upload_url(_principal(), "file-1")
    assert error.value.required_permission == FILES_CHAT_ATTACHMENTS_CREATE

    service.renew_upload_url(_principal("user-1", FILES_CHAT_ATTACHMENTS_CREATE), "file-1")
    assert len(signer.calls) == 1


def test_RegistroInexistenteERecusado() -> None:
    service, _, _ = _service()

    with pytest.raises(StoredFileNotFoundError):
        service.renew_upload_url(_principal(), "file-1")


def test_SemPermissaoDeEnvioARecusaVemAntesDaBusca() -> None:
    service, _, _ = _service()

    with pytest.raises(PermissionDeniedError):
        service.renew_upload_url(_principal("user-1", FILES_READ), "file-1")
