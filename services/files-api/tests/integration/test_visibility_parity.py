"""Paridade entre o `AccessEvaluator` e o predicado SQL (SPEC-002, T029; pesquisa R4).

Cada caso de `tests/support/access_cases.py` e conferido no avaliador (pelo repositorio
em memoria) e no SQL do `PostgresFolderRepository` e do `PostgresFileRepository`: a
pasta aparece em `listFolders` e o arquivo aparece em `searchFiles` exatamente quando o
avaliador da acesso. Sempre roda em SQLite; com `FILES_POSTGRES_URL`, tambem num
PostgreSQL de verdade, com as migracoes aplicadas. Tambem confere os indices unicos.
"""

from __future__ import annotations

import os
import uuid
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import pytest
from access_cases import (
    ACCESS_CASES,
    ALL_FOLDERS,
    FINANCE_DEEP_FOLDER,
    FINANCE_FOLDER,
    FINANCE_SUBFOLDER,
    HOTEL_FOLDER,
    NOW,
    AccessCase,
    grant,
)
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from files_api.application.errors import (
    AccessGrantAlreadyExistsError,
    FolderNameAlreadyExistsError,
)
from files_api.application.ports.file_repository import (
    FileSearch,
    FileSortBy,
    FolderFilter,
)
from files_api.application.ports.folder_repository import FolderListQuery
from files_api.application.ports.visibility import VisibilityScope
from files_api.domain.access import GrantType
from files_api.domain.file import (
    FileContentType,
    FilePurpose,
    FileRecord,
    FileStatus,
    NewFile,
)
from files_api.domain.folder import Folder, FolderHistoryAction, FolderHistoryEntry
from files_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from files_api.infrastructure.database.models import (
    AccessGrantModel,
    EmergencyAccessModel,
    FileModel,
    FolderModel,
)
from files_api.infrastructure.repositories import (
    InMemoryFolderRepository,
    PostgresFileRepository,
    PostgresFolderRepository,
)

POSTGRES_URL = os.environ.get("FILES_POSTGRES_URL", "")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
FILE_ID = "file-case"


@pytest.fixture(params=["sqlite", "postgres"])
def session_factory(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> Iterator[sessionmaker[Session]]:
    if request.param == "sqlite":
        engine = create_database_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(engine)
        yield create_session_factory(engine)
        engine.dispose()
        return

    if not POSTGRES_URL:
        pytest.skip("Defina FILES_POSTGRES_URL com um PostgreSQL de pe para rodar.")
    name = f"files_test_{uuid.uuid4().hex[:12]}"
    admin = create_database_engine(POSTGRES_URL, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'CREATE DATABASE "{name}"'))
    url = make_url(admin.url).set(database=name).render_as_string(hide_password=False)
    try:
        monkeypatch.setenv("DATABASE_URL", url)
        config = Config(str(SERVICE_ROOT / "alembic.ini"))
        config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
        command.upgrade(config, "head")
        engine = create_database_engine(url)
        yield create_session_factory(engine)
        engine.dispose()
    finally:
        with admin.connect() as connection:
            connection.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        admin.dispose()


def _file(case: AccessCase) -> FileRecord:
    record = FileRecord.create(
        file_id=FILE_ID,
        data=NewFile(
            content_type=FileContentType.PDF,
            size_bytes=1024,
            purpose=FilePurpose.GENERAL,
            name="balanco.pdf",
            folder_id=case.folder.folder_id,
        ),
        uploaded_by_id="user-ana",
        now=NOW,
    )
    return replace(record, status=FileStatus.RELEASED, access_mode=case.file_mode)


def _grants(case: AccessCase) -> tuple:
    folder = tuple(
        replace(item, grant_id=f"folder-{item.grant_id}", folder_id=case.folder.folder_id)
        for item in case.folder_grants
    )
    own = tuple(
        replace(item, grant_id=f"file-{item.grant_id}", folder_id=None, file_id=FILE_ID)
        for item in case.file_grants
    )
    parent = tuple(
        replace(item, grant_id=f"parent-{item.grant_id}", folder_id=case.folder.parent_id)
        for item in case.parent_grants
    )
    return folder + own + parent


def _seed_sql(factory: sessionmaker[Session], case: AccessCase) -> None:
    with factory.begin() as session:
        for folder in ALL_FOLDERS:
            session.add(FolderModel.create(folder))
            session.flush()
        if case.file_mode is not None:
            session.add(FileModel.create(_file(case)))
            session.flush()
        for item in _grants(case):
            session.add(AccessGrantModel.create(item))
        for access in case.emergencies:
            session.add(EmergencyAccessModel.create(access))


def _memory(case: AccessCase) -> InMemoryFolderRepository:
    repository = InMemoryFolderRepository()
    repository.seed(folders=ALL_FOLDERS, grants=_grants(case), emergencies=case.emergencies)
    if case.file_mode is not None:
        repository.files.save(_file(case))
    return repository


def _folder_listed(repository, case: AccessCase) -> bool:
    page = repository.list_folders(
        FolderListQuery(
            scope=VisibilityScope(case.context, NOW),
            parent_id=case.folder.parent_id,
            search_text=None,
            offset=0,
            limit=100,
        )
    )
    return case.folder.folder_id in {item.folder.folder_id for item in page.items}


def _file_found(repository, case: AccessCase) -> bool:
    page = repository.search(
        FileSearch(
            status=FileStatus.RELEASED,
            excluded_purposes=frozenset(),
            search_text=None,
            content_type=None,
            uploaded_by_id=None,
            uploaded_from=None,
            uploaded_to=None,
            sort_by=FileSortBy.UPLOADED_AT,
            descending=True,
            offset=0,
            limit=100,
            folder_filter=FolderFilter.ANY,
            visibility=VisibilityScope(case.context, NOW),
        )
    )
    return FILE_ID in {record.file_id for record in page.items}


@pytest.mark.parametrize("case", ACCESS_CASES, ids=lambda case: case.name)
def test_AvaliadorESqlConcordamEmCadaCaso(
    case: AccessCase, session_factory: sessionmaker[Session]
) -> None:
    _seed_sql(session_factory, case)
    memory = _memory(case)

    if case.file_mode is None:
        assert _folder_listed(memory, case) is case.expected
        assert _folder_listed(PostgresFolderRepository(session_factory), case) is case.expected
    else:
        assert _file_found(memory.files, case) is case.expected
        assert _file_found(PostgresFileRepository(session_factory), case) is case.expected


def test_SubpastasEmQualquerNivelSemAsExcluidas(
    session_factory: sessionmaker[Session],
) -> None:
    repository = PostgresFolderRepository(session_factory)
    memory = InMemoryFolderRepository()
    removed = replace(
        FINANCE_SUBFOLDER, folder_id="folder-excluida", name="2025", deleted_at=NOW
    )
    folders = (*ALL_FOLDERS, removed)
    memory.seed(folders=folders)
    with session_factory.begin() as session:
        for folder in folders:
            session.add(FolderModel.create(folder))
            session.flush()

    expected = {FINANCE_SUBFOLDER.folder_id, FINANCE_DEEP_FOLDER.folder_id}
    for source in (repository, memory):
        assert source.list_subfolder_ids(FINANCE_FOLDER.folder_id) == expected
        assert source.list_subfolder_ids(HOTEL_FOLDER.folder_id) == frozenset()


def _history(folder: Folder) -> FolderHistoryEntry:
    return FolderHistoryEntry(
        entry_id=f"history-{folder.folder_id}",
        folder_id=folder.folder_id,
        action=FolderHistoryAction.FOLDER_CREATED,
        actor_id="user-ana",
        occurred_at=NOW,
    )


def test_NomeRepetidoNoMesmoNivelSemDiferenciarMaiusculasERecusado(
    session_factory: sessionmaker[Session],
) -> None:
    repository = PostgresFolderRepository(session_factory)
    repository.create_folder(FINANCE_FOLDER, _history(FINANCE_FOLDER))

    same_level = replace(FINANCE_FOLDER, folder_id="folder-2", name="NOTAS FISCAIS")
    with pytest.raises(FolderNameAlreadyExistsError):
        repository.create_folder(same_level, _history(same_level))

    # Outra unidade dona na raiz e outro nivel aceitam o mesmo nome (FR-023).
    other_owner = replace(HOTEL_FOLDER, name="Notas fiscais")
    repository.create_folder(other_owner, _history(other_owner))
    child = replace(
        FINANCE_FOLDER, folder_id="folder-child", parent_id=FINANCE_FOLDER.folder_id
    )
    repository.create_folder(child, _history(child))


def test_ConcessaoVigenteRepetidaERecusadaEAIndividualVencidaPodeVoltar(
    session_factory: sessionmaker[Session],
) -> None:
    repository = PostgresFolderRepository(session_factory)
    repository.create_folder(FINANCE_FOLDER, _history(FINANCE_FOLDER))
    by_role = grant(GrantType.ROLE, "g-1", role_code="auditoria", folder_id=FINANCE_FOLDER.folder_id)
    repository.add_grant(by_role, None, NOW)
    with pytest.raises(AccessGrantAlreadyExistsError):
        repository.add_grant(replace(by_role, grant_id="g-2"), None, NOW)

    expired = grant(
        GrantType.USER,
        "g-3",
        user_id="user-carla",
        reason="Auditoria",
        expires_at=NOW.replace(year=2025),
        folder_id=FINANCE_FOLDER.folder_id,
    )
    repository.add_grant(expired, None, NOW)
    repository.add_grant(
        replace(expired, grant_id="g-4", expires_at=NOW.replace(year=2027)), None, NOW
    )
    with pytest.raises(AccessGrantAlreadyExistsError):
        repository.add_grant(
            replace(expired, grant_id="g-5", expires_at=NOW.replace(year=2028)), None, NOW
        )
