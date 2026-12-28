"""Busca de arquivos (TASK-ARQ-004)."""

from __future__ import annotations

from dataclasses import replace

import pytest
from storage_fakes import RecordingUsers, file_record

from files_api.application.errors import PermissionDeniedError
from files_api.application.file_search_service import (
    FileSearchCriteria,
    FileSearchService,
)
from files_api.application.ports.file_repository import FilePage, FileSearch, FileSortBy
from files_api.domain.file import FileContentType, FilePurpose, FileStatus
from files_api.domain.permissions import (
    FILES_CREATE,
    FILES_READ,
    GrantedPermission,
    Principal,
)
from files_api.infrastructure.repositories import InMemoryFileRepository

READER = Principal(user_id="reader-1", permissions=(GrantedPermission(FILES_READ),))


class RecordingRepository(InMemoryFileRepository):
    def __init__(self, *records) -> None:
        super().__init__(list(records))
        self.searches: list[FileSearch] = []

    def search(self, query: FileSearch) -> FilePage:
        self.searches.append(query)
        return super().search(query)


def test_BuscaSoLiberadosESemFotoDePerfil() -> None:
    repository = RecordingRepository(
        file_record(file_id="liberado", status=FileStatus.RELEASED),
        file_record(file_id="quarentena", status=FileStatus.QUARANTINED),
        file_record(file_id="removido", status=FileStatus.REMOVED),
        replace(
            file_record(file_id="perfil", status=FileStatus.RELEASED),
            purpose=FilePurpose.PROFILE_PHOTO,
        ),
    )

    result = FileSearchService(repository, RecordingUsers()).search(READER, FileSearchCriteria())

    assert [view.record.file_id for view in result.items] == ["liberado"]
    assert repository.searches[0].status is FileStatus.RELEASED
    # SPEC-001: a busca e so a biblioteca (`general`).
    assert repository.searches[0].excluded_purposes == {
        FilePurpose.PROFILE_PHOTO,
        FilePurpose.PROPERTY_PHOTO,
        FilePurpose.CHAT_ATTACHMENT,
    }


def test_CriteriosDoUsuarioChegamAoRepositorio() -> None:
    repository = RecordingRepository()
    criteria = FileSearchCriteria(
        page=3,
        page_size=10,
        search="fachada",
        content_type=FileContentType.PNG,
        uploaded_by_id="user-2",
        sort_by=FileSortBy.NAME,
        descending=False,
    )

    FileSearchService(repository, RecordingUsers()).search(READER, criteria)

    query = repository.searches[0]
    assert (query.offset, query.limit) == (20, 10)
    assert query.search_text == "fachada"
    assert query.content_type is FileContentType.PNG
    assert query.uploaded_by_id == "user-2"
    assert (query.sort_by, query.descending) == (FileSortBy.NAME, False)


def test_PaginaAlemDaUltimaBuscaAUltima() -> None:
    repository = RecordingRepository(
        *(file_record(file_id=f"f-{index}", status=FileStatus.RELEASED) for index in range(3))
    )

    result = FileSearchService(repository, RecordingUsers()).search(
        READER, FileSearchCriteria(page=5, page_size=2)
    )

    assert (result.page, result.total_items, result.total_pages) == (2, 3, 2)
    assert len(result.items) == 1
    assert [query.offset for query in repository.searches] == [8, 2]


def test_SemResultadosMantemAPaginaPedidaEZeroPaginas() -> None:
    result = FileSearchService(RecordingRepository(), RecordingUsers()).search(
        READER, FileSearchCriteria(page=4)
    )

    assert (result.items, result.page, result.total_items, result.total_pages) == (
        (),
        4,
        0,
        0,
    )


@pytest.mark.parametrize(
    "permissions",
    [
        (),
        (GrantedPermission(FILES_CREATE),),
        (GrantedPermission(FILES_READ, scope="self"),),
    ],
)
def test_SemFilesReadIrrestritaERecusadoAntesDaBusca(permissions) -> None:
    repository = RecordingRepository()

    with pytest.raises(PermissionDeniedError) as error:
        FileSearchService(repository, RecordingUsers()).search(
            Principal(user_id="user-2", permissions=permissions), FileSearchCriteria()
        )

    assert error.value.required_permission == FILES_READ
    assert repository.searches == []


def test_UmaConsultaDeNomesPorPaginaSemRepetirQuemEnviou() -> None:
    released = FileStatus.RELEASED
    repository = RecordingRepository(
        file_record(file_id="a", status=released),
        file_record(file_id="b", status=released),
        replace(file_record(file_id="c", status=released), uploaded_by_id="user-2"),
    )
    users = RecordingUsers(names={"user-1": "Ana Prado"})

    result = FileSearchService(repository, users).search(READER, FileSearchCriteria(), "corr-1")

    assert [(view.record.file_id, view.uploaded_by_name) for view in result.items] == [
        ("c", None),
        ("b", "Ana Prado"),
        ("a", "Ana Prado"),
    ]
    assert users.calls == [(["user-2", "user-1"], "corr-1")]
