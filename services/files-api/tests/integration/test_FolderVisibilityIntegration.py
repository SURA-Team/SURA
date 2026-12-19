"""Visibilidade das pastas de ponta a ponta no SQL (SPEC-002, T038 e T105; ADR-054).

Os casos de uso rodam sobre os repositorios SQL, com Usuarios e Estrutura falsos: a raiz
com a subpasta sem a pasta-mae (US1-c11, `DEC-081` q1), a pagina da busca contada depois
do predicado, a fonte fora do ar (ADR-007) e, so no PostgreSQL, a corrida entre a
exclusao da pasta e um envio para ela (pesquisa, R8).
"""

from __future__ import annotations

import threading

import pytest
from folder_harness import (
    ADMIN,
    AUDITOR,
    CID,
    FIN,
    FIN_MANAGER,
    HOTEL_MANAGER,
    HQ,
    HR,
    HR_MANAGER,
    START,
    FolderHarness,
    principal,
    role,
    unit,
)
from sqlalchemy.orm import Session, sessionmaker

from files_api.api.folder_presenters import present_folder
from files_api.application.errors import (
    AccessSourceUnavailableError,
    FolderAccessDeniedError,
)
from files_api.application.file_search_service import FileSearchCriteria
from files_api.application.ports.folder_repository import FolderDeletion
from files_api.domain.file import FileContentType, FilePurpose, FileRecord, NewFile
from files_api.domain.folder import FolderHistoryAction, FolderHistoryEntry
from files_api.infrastructure.repositories import (
    PostgresFileRepository,
    PostgresFolderRepository,
)

# Tempo que uma operacao bloqueada precisa ficar parada para contar como "esperando".
BLOCKED_FOR = 0.5
TIMEOUT = 10


def _list(harness: FolderHarness, user_id: str, parent_id=None, page=1, page_size=20):
    return harness.folder_service.list(
        principal(user_id), parent_id, None, page, page_size, CID
    )


def _names(harness: FolderHarness, user_id: str, parent_id=None) -> list[str]:
    return [view.folder.name for view in _list(harness, user_id, parent_id).page.items]


def _grant(harness: FolderHarness, folder_id: str, data) -> str:
    view = harness.grants.create_folder_grant(principal(FIN_MANAGER), folder_id, data, CID)
    return view.grant.grant_id


# --- Nomes das pastas da raiz ao admin (FR-024) ---


def test_AdminRecebeAsPastasDaRaizTrancadas(harness: FolderHarness) -> None:
    contracts = harness.create_folder("Contratos").folder
    harness.create_folder("Notas", parent_id=contracts.folder_id)
    harness.create_folder("Fiscal")

    listed = _list(harness, ADMIN, page_size=1)

    assert listed.page.total_items == 2
    assert [(view.folder.name, view.content_locked) for view in listed.page.items] == [
        ("Contratos", True)
    ]
    assert [view.content_locked for view in _list(harness, FIN_MANAGER).page.items] == [
        False,
        False,
    ]
    assert _names(harness, HR_MANAGER) == []


# --- Raiz e subpasta sem a pasta-mae (US1-c11) ---


def test_SubpastaConcedidaApareceNaRaizSemAPastaMae(harness: FolderHarness) -> None:
    parent = harness.create_folder("Notas fiscais").folder
    child = harness.create_folder("2026", parent_id=parent.folder_id).folder
    _grant(harness, child.folder_id, unit(HQ, HR))

    listed = _list(harness, AUDITOR)

    assert listed.page.total_items == 1
    [view] = listed.page.items
    assert view.folder.folder_id == child.folder_id
    assert view.shared_without_parent is True
    assert (view.owner.property_id, view.owner.property_name) == (HQ, "Sede")
    assert (view.owner.sector_id, view.owner.sector_name) == (FIN, "Financeiro")
    # Nem o identificador nem o nome da pasta-mae chegam a quem nao a acessa (FR-022).
    body = str(present_folder(view))
    assert parent.folder_id not in body
    assert parent.name not in body
    with pytest.raises(FolderAccessDeniedError):
        harness.folder_service.get(principal(AUDITOR), parent.folder_id, CID)

    # Quem acessa a pasta-mae encontra a subpasta dentro dela, e nao na raiz.
    assert _names(harness, FIN_MANAGER) == ["Notas fiscais"]
    assert _names(harness, FIN_MANAGER, parent.folder_id) == ["2026"]


def test_ConcessaoDaPastaMaeNaoAlcancaASubpasta(harness: FolderHarness) -> None:
    parent = harness.create_folder("Notas fiscais").folder
    harness.create_folder("2026", parent_id=parent.folder_id)
    _grant(harness, parent.folder_id, unit(HQ, HR))

    assert _names(harness, AUDITOR) == ["Notas fiscais"]
    assert _names(harness, AUDITOR, parent.folder_id) == []


# --- Busca com o predicado ---


def test_BuscaPaginaSoOsArquivosAcessiveis(harness: FolderHarness) -> None:
    shared = harness.create_folder("Compartilhada").folder
    closed = harness.create_folder("Fechada").folder
    _grant(harness, shared.folder_id, role("auditoria"))
    for index in range(5):
        harness.put_file(shared.folder_id, f"aberto-{index}")
        harness.put_file(closed.folder_id, f"fechado-{index}")
    harness.put_file(None, "sem-pasta")

    found: list[str] = []
    for page in (1, 2, 3):
        result = harness.search.search(
            principal(AUDITOR), FileSearchCriteria(page=page, page_size=2), CID
        )
        # O total conta depois do predicado: nao revela que ha arquivos escondidos.
        assert (result.total_items, result.total_pages) == (6, 3)
        assert len(result.items) == 2
        found += [view.record.file_id for view in result.items]

    assert sorted(found) == [*(f"aberto-{index}" for index in range(5)), "sem-pasta"]


def test_BuscaSemPastaNaoConsultaAsFontes(harness: FolderHarness) -> None:
    folder = harness.create_folder().folder
    harness.put_file(folder.folder_id, "na-pasta")
    harness.put_file(None, "sem-pasta")
    harness.users.down = harness.organization.down = True

    result = harness.search.search(
        principal(AUDITOR), FileSearchCriteria(without_folder=True), CID
    )

    assert [view.record.file_id for view in result.items] == ["sem-pasta"]


# --- Fonte fora do ar (fail closed, ADR-007) ---


def test_EstruturaForaEscondeSoOQueDependiaDela(harness: FolderHarness) -> None:
    by_role = harness.create_folder("Por perfil").folder
    by_manager = harness.create_folder("So da unidade").folder
    _grant(harness, by_role.folder_id, unit(HQ, HR))
    harness.put_file(by_role.folder_id, "concedido")
    harness.put_file(by_manager.folder_id, "da-unidade")
    harness.organization.down = True

    # O vinculo oficial vem de Usuarios, que responde: a concessao continua valendo.
    assert _names(harness, AUDITOR) == ["Por perfil"]
    # O responsavel so chegava as pastas pela Estrutura: a lista as esconde, sem erro.
    assert _names(harness, FIN_MANAGER) == []
    assert (
        harness.search.search(principal(FIN_MANAGER), FileSearchCriteria(), CID).total_items == 0
    )


def test_UsuariosForaEscondeSoOQueDependiaDele(harness: FolderHarness) -> None:
    folder = harness.create_folder("Contratos").folder
    _grant(harness, folder.folder_id, role("auditoria"))
    harness.users.down = True

    assert _names(harness, AUDITOR) == []
    assert _names(harness, FIN_MANAGER) == ["Contratos"]


@pytest.mark.parametrize("source", ["users", "organization"])
def test_AberturaDiretaSemConfirmarResponde503(harness: FolderHarness, source: str) -> None:
    folder = harness.create_folder().folder
    harness.put_file(folder.folder_id)
    _grant(harness, folder.folder_id, role("auditoria"))
    getattr(harness, source).down = True
    # A negacao depende da fonte que nao respondeu: 503, e nunca 403 nem o conteudo.
    person = principal(HR_MANAGER if source == "organization" else AUDITOR)

    with pytest.raises(AccessSourceUnavailableError):
        harness.folder_service.get(person, folder.folder_id, CID)
    with pytest.raises(AccessSourceUnavailableError):
        harness.query.get(person, "file-1", CID)
    with pytest.raises(AccessSourceUnavailableError):
        harness.search.search(person, FileSearchCriteria(folder_id=folder.folder_id), CID)
    with pytest.raises(AccessSourceUnavailableError):
        harness.grants.get_folder_access(person, folder.folder_id, CID)


def test_ComAsFontesNoArANegacaoE403(harness: FolderHarness) -> None:
    folder = harness.create_folder().folder

    for user_id in (HOTEL_MANAGER, HR_MANAGER, AUDITOR, ADMIN):
        with pytest.raises(FolderAccessDeniedError):
            harness.folder_service.get(principal(user_id), folder.folder_id, CID)


# --- Exclusao x envio (T105; pesquisa, R8) ---


class _Background:
    def __init__(self, target) -> None:
        self.result: object = None
        self.error: BaseException | None = None
        self._thread = threading.Thread(target=self._run, args=(target,), daemon=True)
        self._thread.start()

    def _run(self, target) -> None:
        try:
            self.result = target()
        except BaseException as error:  # noqa: BLE001
            self.error = error

    def is_waiting(self) -> bool:
        self._thread.join(BLOCKED_FOR)
        return self._thread.is_alive()

    def wait(self) -> object:
        self._thread.join(TIMEOUT)
        assert not self._thread.is_alive(), "a operacao nao terminou"
        if self.error is not None:
            raise self.error
        return self.result


def _upload(folder_id: str) -> FileRecord:
    return FileRecord.create(
        file_id="file-corrida",
        data=NewFile(
            content_type=FileContentType.PDF,
            size_bytes=10,
            purpose=FilePurpose.GENERAL,
            name="nota.pdf",
            folder_id=folder_id,
        ),
        uploaded_by_id=FIN_MANAGER,
        now=START,
    )


def _delete(repository: PostgresFolderRepository, folder_id: str) -> FolderDeletion:
    history = FolderHistoryEntry(
        entry_id="history-corrida",
        folder_id=folder_id,
        action=FolderHistoryAction.FOLDER_DELETED,
        actor_id=FIN_MANAGER,
        occurred_at=START,
    )
    return repository.delete_folder(folder_id, FIN_MANAGER, START, history)


@pytest.fixture
def race(postgres_factory: sessionmaker[Session]) -> FolderHarness:
    return FolderHarness(
        folders=PostgresFolderRepository(postgres_factory),
        files=PostgresFileRepository(postgres_factory),
    )


def _hold_until_waiting(monkeypatch: pytest.MonkeyPatch, start_other) -> list[_Background]:
    """A primeira operacao bloqueia a pasta e, antes de terminar, a outra comeca."""

    from files_api.infrastructure.repositories import (
        postgres_folder_repository as module,
    )

    original = module._lock_folder
    others: list[_Background] = []

    def lock(session, folder_id):
        model = original(session, folder_id)
        if not others:
            others.append(None)
            others[0] = _Background(start_other)
            assert others[0].is_waiting(), "a outra operacao nao esperou o bloqueio da pasta"
        return model

    monkeypatch.setattr(module, "_lock_folder", lock)
    return others


def test_EnvioQueChegaDuranteAExclusaoERecusado(
    race: FolderHarness, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder_id = race.create_folder().folder.folder_id
    others = _hold_until_waiting(
        monkeypatch, lambda: race.folders.save_file_in_folder(_upload(folder_id))
    )

    assert _delete(race.folders, folder_id).deleted is True

    assert others[0].wait() is False
    assert race.files.get_by_id("file-corrida") is None


def test_ExclusaoQueChegaDuranteOEnvioEncontraOArquivo(
    race: FolderHarness, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder_id = race.create_folder().folder.folder_id
    others = _hold_until_waiting(monkeypatch, lambda: _delete(race.folders, folder_id))

    assert race.folders.save_file_in_folder(_upload(folder_id)) is True

    deletion = others[0].wait()
    assert (deletion.deleted, deletion.has_files) == (False, True)
    assert race.folders.get_folder(folder_id) is not None
