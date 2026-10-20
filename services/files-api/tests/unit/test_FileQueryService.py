"""Consulta do detalhe do arquivo (TASK-ARQ-003)."""

from __future__ import annotations

import pytest
from storage_fakes import file_record

from files_api.application.errors import PermissionDeniedError, StoredFileNotFoundError
from files_api.application.file_query_service import FileQueryService
from files_api.domain.file import FileStatus
from files_api.domain.permissions import (
    FILES_CREATE,
    FILES_READ,
    GrantedPermission,
    Principal,
)
from files_api.infrastructure.repositories import InMemoryFileRepository

READER = Principal(user_id="reader-1", permissions=(GrantedPermission(FILES_READ),))


def _service(*records) -> FileQueryService:
    return FileQueryService(InMemoryFileRepository(list(records)))


@pytest.mark.parametrize(
    "status",
    [FileStatus.QUARANTINED, FileStatus.RELEASED, FileStatus.REMOVED],
)
def test_DetalheEAtendidoEmQualquerSituacao(status: FileStatus) -> None:
    record = file_record(status=status)

    assert _service(record).get(READER, "file-1") == record


def test_ArquivoInexistenteERecusado() -> None:
    with pytest.raises(StoredFileNotFoundError):
        _service().get(READER, "file-1")


@pytest.mark.parametrize(
    "permissions",
    [
        (),
        (GrantedPermission(FILES_CREATE),),
        (GrantedPermission(FILES_READ, scope="self"),),
    ],
)
def test_SemFilesReadIrrestritaERecusado(permissions) -> None:
    service = _service(file_record())

    with pytest.raises(PermissionDeniedError) as error:
        service.get(Principal(user_id="user-2", permissions=permissions), "file-1")

    assert error.value.required_permission == FILES_READ
