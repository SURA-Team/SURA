"""Criar, listar, renomear e excluir pasta (SPEC-002 US1 e US6; T035 e T104; ADR-054)."""

from __future__ import annotations

import pytest
from folder_harness import (
    ADMIN,
    AUDITOR,
    CID,
    DIRECTOR_PRINCIPAL,
    FIN,
    FIN_MANAGER,
    HOTEL,
    HOTEL_MANAGER,
    HQ,
    HQ_MANAGER,
    HR_MANAGER,
    FolderHarness,
    principal,
    role,
)

from files_api.application.errors import (
    AccessSourceUnavailableError,
    FolderAccessDeniedError,
    FolderNameAlreadyExistsError,
    FolderNotEmptyError,
    FolderNotFoundError,
    InvalidFileInputError,
    PermissionDeniedError,
)
from files_api.application.ports.user_access_directory import DirectoryUnavailableError
from files_api.domain.access_audit import AccessAuditCategory
from files_api.domain.file import FileStatus
from files_api.domain.folder import OwnerUnit
from files_api.domain.permissions import FILES_READ


@pytest.fixture
def h() -> FolderHarness:
    return FolderHarness()


def _list(h: FolderHarness, user: str, parent_id: str | None = None, **kwargs):
    who = kwargs.pop("as_principal", None) or principal(user)
    return h.folder_service.list(who, parent_id, kwargs.get("search"), 1, 20, CID)


def _names(listing) -> list[str]:
    return [view.folder.name for view in listing.page.items]


# --- Criar (FR-001, FR-002) ---


def test_US1c1_ResponsavelDoHotelCriaPastaDaPropriedade(h: FolderHarness) -> None:
    view = h.create_folder("Manutencao", by=HOTEL_MANAGER)

    assert view.folder.owner == OwnerUnit(HOTEL)
    assert view.owner.property_name == "Hotel Centro"
    assert view.can_manage_access is True
    # Nenhuma concessao automatica: quem criou acessa por ser responsavel.
    assert h.folders.list_grants(folder_id=view.folder.folder_id) == ()
    assert h.history_actions(view.folder.folder_id) == ["folderCreated"]
    assert h.audit.events[0].category is AccessAuditCategory.REGISTRATION_CHANGES
    assert h.audit.events[0].user_id == HOTEL_MANAGER


def test_US1c2_PastaESubpastaDoFinanceiroSaoDoSetor(h: FolderHarness) -> None:
    parent = h.create_folder().folder
    child = h.create_folder("Notas", parent_id=parent.folder_id).folder

    assert parent.owner == child.owner == OwnerUnit(HQ, FIN)
    assert _names(_list(h, FIN_MANAGER, parent.folder_id)) == ["Notas"]


def test_US1c10_QuemNaoEResponsavelNaoCria(h: FolderHarness) -> None:
    with pytest.raises(FolderAccessDeniedError) as denied:
        h.create_folder(by=AUDITOR)

    assert denied.value.reason == "unitManager"
    assert _list(h, AUDITOR).can_create_folder is False
    assert _list(h, FIN_MANAGER).can_create_folder is True


def test_ResponsavelDaSedeSemSetorNaoTemUnidadeDonaNaRaiz(h: FolderHarness) -> None:
    with pytest.raises(FolderAccessDeniedError) as denied:
        h.create_folder(by=HQ_MANAGER)

    assert denied.value.reason == "ownerUnit"
    assert h.audit.events == []


def test_SubpastaSoPeloResponsavelDaUnidadeDonaDaMae(h: FolderHarness) -> None:
    parent = h.create_folder().folder

    with pytest.raises(FolderAccessDeniedError) as denied:
        h.create_folder("Outra", by=HR_MANAGER, parent_id=parent.folder_id)

    assert denied.value.reason == "unitManager"
    assert _list(h, HR_MANAGER).can_create_folder is True  # na raiz, a do RH


def test_PastaMaeInexistenteRecusaPeloCampo(h: FolderHarness) -> None:
    with pytest.raises(InvalidFileInputError) as invalid:
        h.create_folder(parent_id="nao-existe")

    assert invalid.value.field == "parentId"


def test_EstruturaForaImpedeCriarSemRegistrarNada(h: FolderHarness) -> None:
    h.organization.down = True

    # As duas viram 503 `SERVICE_UNAVAILABLE` no handler (fail closed).
    with pytest.raises((AccessSourceUnavailableError, DirectoryUnavailableError)):
        h.create_folder()

    assert h.audit.events == []


# --- Nome unico no mesmo nivel (FR-023, US1-c12) ---


def test_US1c12_NomeRepetidoNaMesmaUnidadeERecusado(h: FolderHarness) -> None:
    h.create_folder("Contratos")

    with pytest.raises(FolderNameAlreadyExistsError):
        h.create_folder("CONTRATOS")

    # Outra unidade dona na raiz pode usar o mesmo nome.
    assert h.create_folder("Contratos", by=HR_MANAGER).folder.owner == OwnerUnit(HQ, "sector-hr")


def test_US1c12_NomeRepetidoEntreIrmasERecusadoNaRenomeacao(h: FolderHarness) -> None:
    parent = h.create_folder().folder
    h.create_folder("Notas", parent_id=parent.folder_id)
    other = h.create_folder("Recibos", parent_id=parent.folder_id).folder

    with pytest.raises(FolderNameAlreadyExistsError):
        h.folder_service.rename(principal(FIN_MANAGER), other.folder_id, "notas", CID)


# --- Listar (US1-c3, US1-c11, US4-c1) ---


def test_US1c3_SubpastaNaoConcedidaNaoApareceNemAbre(h: FolderHarness) -> None:
    parent = h.create_folder().folder
    child = h.create_folder("Notas", parent_id=parent.folder_id).folder
    h.grants.create_folder_grant(principal(FIN_MANAGER), parent.folder_id, role("auditoria"), CID)

    assert _names(_list(h, AUDITOR)) == ["Contratos"]
    assert _names(_list(h, AUDITOR, parent.folder_id)) == []
    with pytest.raises(FolderAccessDeniedError) as denied:
        h.folder_service.get(principal(AUDITOR), child.folder_id, CID)
    assert denied.value.reason == "folderAccess"


def test_US1c11_SubpastaCompartilhadaApareceNaRaizSemAMae(h: FolderHarness) -> None:
    parent = h.create_folder().folder
    child = h.create_folder("Notas", parent_id=parent.folder_id).folder
    h.grants.create_folder_grant(principal(FIN_MANAGER), child.folder_id, role("auditoria"), CID)

    listing = _list(h, AUDITOR)

    assert [(v.folder.name, v.shared_without_parent) for v in listing.page.items] == [
        ("Notas", True)
    ]
    assert listing.page.items[0].owner.sector_name == "Financeiro"


def test_US2c4_US2c5_ResponsavelDeOutraUnidadeNaoVe(h: FolderHarness) -> None:
    h.create_folder()

    assert _names(_list(h, HR_MANAGER)) == []
    assert _names(_list(h, HQ_MANAGER)) == []


def test_US4c1_DiretoriaVeTodasSemConsultarAsFontes(h: FolderHarness) -> None:
    h.create_folder()
    h.create_folder("Manutencao", by=HOTEL_MANAGER)
    h.users.calls.clear()
    h.organization.calls.clear()
    h.users.down = h.organization.down = True

    listing = h.folder_service.list(DIRECTOR_PRINCIPAL, None, None, 1, 20, CID)

    assert sorted(_names(listing)) == ["Contratos", "Manutencao"]
    assert listing.can_create_folder is False  # sem files.files.create
    # So os nomes das unidades consultam a Estrutura, e com tolerancia a falha.
    assert not any("roles" in call or "link" in call for call in h.users.calls)


def test_BuscaPeloNome(h: FolderHarness) -> None:
    h.create_folder("Contratos 2026")
    h.create_folder("Recibos")

    assert _names(_list(h, FIN_MANAGER, search="contr")) == ["Contratos 2026"]


def test_SemLeituraNaoLista(h: FolderHarness) -> None:
    with pytest.raises(PermissionDeniedError):
        h.folder_service.list(principal(FIN_MANAGER, "files.files.create"), None, None, 1, 20, CID)


# --- Renomear (US1-c9, FR-019) ---


def test_US1c9_RenomeiaComHistoricoEAuditoria(h: FolderHarness) -> None:
    folder = h.create_folder().folder

    view = h.folder_service.rename(principal(FIN_MANAGER), folder.folder_id, " Contratos 2027 ", CID)

    assert view.folder.name == "Contratos 2027"
    history = h.folders.list_history(folder.folder_id)
    assert [e.action.value for e in history] == ["folderCreated", "folderRenamed"]
    assert history[-1].actor_id == FIN_MANAGER
    assert h.audit_actions() == ["folder_created", "folder_renamed"]


def test_RenomearComOMesmoNomeNaoGravaNada(h: FolderHarness) -> None:
    folder = h.create_folder().folder

    h.folder_service.rename(principal(FIN_MANAGER), folder.folder_id, "Contratos", CID)

    assert h.history_actions(folder.folder_id) == ["folderCreated"]


def test_QuemSoAcessaPelaConcessaoTambemRenomeia(h: FolderHarness) -> None:
    folder = h.create_folder().folder
    h.grants.create_folder_grant(principal(FIN_MANAGER), folder.folder_id, role("auditoria"), CID)

    view = h.folder_service.rename(principal(AUDITOR), folder.folder_id, "Auditada", CID)

    assert view.folder.name == "Auditada"
    with pytest.raises(FolderAccessDeniedError):
        h.folder_service.rename(principal(HR_MANAGER), folder.folder_id, "Outra", CID)


# --- Excluir (US6) ---


@pytest.mark.parametrize("status", [FileStatus.RELEASED, FileStatus.QUARANTINED])
def test_US6c1_PastaComArquivoNaoEExcluida(h: FolderHarness, status: FileStatus) -> None:
    folder = h.create_folder().folder
    h.put_file(folder.folder_id, status=status)

    with pytest.raises(FolderNotEmptyError) as blocked:
        h.folder_service.delete(principal(FIN_MANAGER), folder.folder_id, CID)

    assert (blocked.value.has_files, blocked.value.has_subfolders) == (True, False)
    assert h.folders.get_folder(folder.folder_id).is_deleted is False
    assert h.history_actions(folder.folder_id) == ["folderCreated"]


def test_US6c1_PastaComSubpastaNaoEExcluida(h: FolderHarness) -> None:
    parent = h.create_folder().folder
    h.create_folder("Notas", parent_id=parent.folder_id)

    with pytest.raises(FolderNotEmptyError) as blocked:
        h.folder_service.delete(principal(FIN_MANAGER), parent.folder_id, CID)

    assert (blocked.value.has_files, blocked.value.has_subfolders) == (False, True)


def test_US6c2_PastaVaziaSaiDaListaComHistoricoEAuditoria(h: FolderHarness) -> None:
    folder = h.create_folder().folder
    h.grants.create_folder_grant(principal(FIN_MANAGER), folder.folder_id, role("auditoria"), CID)

    h.folder_service.delete(principal(FIN_MANAGER), folder.folder_id, CID)

    assert _names(_list(h, FIN_MANAGER)) == []
    assert h.history_actions(folder.folder_id)[-1] == "folderDeleted"
    deleted = h.audit.events[-1]
    assert (deleted.action.value, deleted.user_id, deleted.occurred_at) == (
        "folder_deleted",
        FIN_MANAGER,
        h.now,
    )
    with pytest.raises(FolderNotFoundError):
        h.folder_service.get(principal(FIN_MANAGER), folder.folder_id, CID)
    with pytest.raises(FolderNotFoundError):
        h.folder_service.delete(principal(FIN_MANAGER), folder.folder_id, CID)


# --- Nomes das pastas da raiz ao admin (FR-024; plano, D5) ---


def _admin_list(h: FolderHarness, search: str | None = None, parent_id: str | None = None):
    who = principal(ADMIN, FILES_READ)
    return h.folder_service.list(who, parent_id, search, 1, 20, CID)


def test_US5c7_AdminRecebeAsPastasDaRaizTrancadas(h: FolderHarness) -> None:
    contracts = h.create_folder("Contratos").folder
    h.create_folder("Notas", parent_id=contracts.folder_id)
    h.create_folder("Manutencao", by=HOTEL_MANAGER)

    listing = _admin_list(h)

    # So as da raiz, com a unidade dona: a subpasta segue escondida.
    assert _names(listing) == ["Contratos", "Manutencao"]
    assert listing.page.total_items == 2
    assert [view.content_locked for view in listing.page.items] == [True, True]
    assert listing.page.items[0].owner.sector_name == "Financeiro"
    assert listing.page.items[0].can_manage_access is False
    assert listing.can_create_folder is False


def test_US5c7_BuscaDoAdminFiltraPeloNomeDaPastaDaRaiz(h: FolderHarness) -> None:
    h.create_folder("Contratos")
    h.create_folder("Fiscal")

    assert _names(_admin_list(h, search="contr")) == ["Contratos"]


def test_US5c7_PastaComEmergenciaAbertaNaoVemTrancada(h: FolderHarness) -> None:
    contracts = h.create_folder("Contratos").folder
    h.create_folder("Fiscal")
    h.emergency.open(principal(ADMIN, FILES_READ), contracts.folder_id, "Motivo", CID)

    locked = {view.folder.name: view.content_locked for view in _admin_list(h).page.items}

    assert locked == {"Contratos": False, "Fiscal": True}


def test_US5c7_AdminNaoListaDentroDaPastaTrancada(h: FolderHarness) -> None:
    contracts = h.create_folder("Contratos").folder

    with pytest.raises(FolderAccessDeniedError):
        _admin_list(h, parent_id=contracts.folder_id)


def test_US5c7_QuemNaoEAdminNaoRecebePastaSemAcesso(h: FolderHarness) -> None:
    h.create_folder("Contratos")

    listing = _list(h, HR_MANAGER)

    assert _names(listing) == []


def test_US5c7_SemOsPerfisNinguemRecebePastaTrancada(h: FolderHarness) -> None:
    h.create_folder("Contratos")
    h.users.down = True

    assert _names(_admin_list(h)) == []
