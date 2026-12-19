"""Acesso de emergencia do `admin` e opcoes da concessao (SPEC-002 US5 e D1; T091 e T059).

O aviso aos responsaveis (US5-c2, T100) espera a SPEC-040 (E4) e nao e testado aqui.
"""

from __future__ import annotations

from datetime import timedelta

import pytest
from folder_harness import (
    ADMIN,
    AUDITOR,
    CID,
    FIN_MANAGER,
    HR_MANAGER,
    FolderHarness,
    principal,
)

from files_api.application.errors import (
    AccessSourceUnavailableError,
    EmergencyAccessAlreadyOpenError,
    EmergencyAccessNotFoundError,
    FolderAccessDeniedError,
    InvalidFileInputError,
)
from files_api.application.file_search_service import FileSearchCriteria
from files_api.application.ports.user_access_directory import DirectoryUnavailableError
from files_api.domain.access_audit import AccessAuditCategory

ADMIN_P = principal(ADMIN)


@pytest.fixture
def h() -> FolderHarness:
    return FolderHarness()


@pytest.fixture
def folder_id(h: FolderHarness) -> str:
    return h.create_folder().folder.folder_id


def test_US5c1_AdminSemEmergenciaENegado(h: FolderHarness, folder_id: str) -> None:
    with pytest.raises(FolderAccessDeniedError) as denied:
        h.folder_service.get(ADMIN_P, folder_id, CID)

    assert denied.value.reason == "folderAccess"


def test_US5c2_AbreNaHoraComMotivoNaAuditoria(h: FolderHarness, folder_id: str) -> None:
    view = h.emergency.open(ADMIN_P, folder_id, " Arquivo corrompido ", CID)

    assert view.active is True
    assert view.access.expires_at == h.now + timedelta(hours=1)
    assert view.opened_by_name == "Paulo"
    event = h.audit.events[-1]
    assert (event.action.value, event.category, event.user_id, event.occurred_at) == (
        "emergency_access_opened",
        AccessAuditCategory.EXCEPTIONAL_FILE_ACCESS,
        ADMIN,
        h.now,
    )
    assert event.details["reason"] == "Arquivo corrompido"
    assert h.folder_service.get(ADMIN_P, folder_id, CID).emergency.emergency_id == (
        view.access.emergency_id
    )


def test_UmaEmergenciaVigentePorPasta(h: FolderHarness, folder_id: str) -> None:
    first = h.emergency.open(ADMIN_P, folder_id, "Motivo", CID)

    with pytest.raises(EmergencyAccessAlreadyOpenError) as already:
        h.emergency.open(ADMIN_P, folder_id, "Outro", CID)

    assert already.value.emergency_id == first.access.emergency_id


@pytest.mark.parametrize("reason", ["", "   ", "a\u0000b"])
def test_US5c3_SemMotivoNaoAbre(h: FolderHarness, folder_id: str, reason: str) -> None:
    with pytest.raises(InvalidFileInputError) as invalid:
        h.emergency.open(ADMIN_P, folder_id, reason, CID)

    assert invalid.value.field == "reason"
    assert h.audit_actions() == ["folder_created"]


def test_SoOAdminAbre(h: FolderHarness, folder_id: str) -> None:
    with pytest.raises(FolderAccessDeniedError) as denied:
        h.emergency.open(principal(FIN_MANAGER), folder_id, "Motivo", CID)

    assert denied.value.reason == "adminOnly"
    h.users.down = True
    with pytest.raises(AccessSourceUnavailableError):
        h.emergency.open(ADMIN_P, folder_id, "Motivo", CID)


def test_US5c4_DepoisDe1HoraVoltaASerNegado(h: FolderHarness, folder_id: str) -> None:
    h.emergency.open(ADMIN_P, folder_id, "Motivo", CID)
    h.advance(timedelta(minutes=59))
    h.folder_service.get(ADMIN_P, folder_id, CID)

    h.advance(timedelta(minutes=1))

    with pytest.raises(FolderAccessDeniedError):
        h.folder_service.get(ADMIN_P, folder_id, CID)
    # Encerrada, pode abrir outra.
    assert h.emergency.open(ADMIN_P, folder_id, "De novo", CID).active


def test_US5c5_ArquivosAcessadosNaEmergenciaVaoParaAAuditoria(
    h: FolderHarness, folder_id: str
) -> None:
    record = h.put_file(folder_id)
    emergency = h.emergency.open(ADMIN_P, folder_id, "Motivo", CID).access

    h.query.get(ADMIN_P, record.file_id, CID)
    h.search.search(ADMIN_P, FileSearchCriteria(folder_id=folder_id), CID)

    used = [e for e in h.audit.events if e.action.value == "emergency_file_accessed"]
    assert len(used) == 2
    assert all(e.file_id == record.file_id and e.folder_id == folder_id for e in used)
    assert all(e.details["emergencyAccessId"] == emergency.emergency_id for e in used)
    # O acesso normal de quem e responsavel nao vai para a auditoria excepcional.
    h.query.get(principal(FIN_MANAGER), record.file_id, CID)
    assert len([e for e in h.audit.events if e.action.value == "emergency_file_accessed"]) == 2


def test_US5c6_AEmergenciaAlcancaAsSubpastasEmQualquerNivel(
    h: FolderHarness, folder_id: str
) -> None:
    child = h.create_folder("2026", parent_id=folder_id).folder.folder_id
    sibling = h.create_folder("Notas fiscais").folder.folder_id
    emergency = h.emergency.open(ADMIN_P, folder_id, "Motivo", CID).access
    # Criada durante a emergencia, tambem entra.
    deep = h.create_folder("Dezembro", parent_id=child).folder.folder_id
    record = h.put_file(deep)

    for reached in (child, deep):
        view = h.folder_service.get(ADMIN_P, reached, CID)
        assert view.emergency.emergency_id == emergency.emergency_id
    h.query.get(ADMIN_P, record.file_id, CID)

    used = h.audit.events[-1]
    assert used.action.value == "emergency_file_accessed"
    assert (used.folder_id, used.details["emergencyAccessId"]) == (deep, emergency.emergency_id)
    with pytest.raises(FolderAccessDeniedError):
        h.folder_service.get(ADMIN_P, sibling, CID)

    h.advance(timedelta(hours=1))
    with pytest.raises(FolderAccessDeniedError):
        h.folder_service.get(ADMIN_P, deep, CID)


def test_US5c6_AEmergenciaDaSubpastaNaoAbreAPastaMae(h: FolderHarness, folder_id: str) -> None:
    child = h.create_folder("2026", parent_id=folder_id).folder.folder_id
    h.emergency.open(ADMIN_P, child, "Motivo", CID)

    assert h.folder_service.get(ADMIN_P, child, CID).emergency is not None
    with pytest.raises(FolderAccessDeniedError):
        h.folder_service.get(ADMIN_P, folder_id, CID)


def test_ConsultaDaEmergenciaPorQuemAbriuOuPeloResponsavel(
    h: FolderHarness, folder_id: str
) -> None:
    opened = h.emergency.open(ADMIN_P, folder_id, "Motivo", CID).access.emergency_id

    assert h.emergency.get(ADMIN_P, folder_id, opened, CID).active
    assert h.emergency.get(principal(FIN_MANAGER), folder_id, opened, CID).active
    with pytest.raises(FolderAccessDeniedError) as denied:
        h.emergency.get(principal(HR_MANAGER), folder_id, opened, CID)
    assert denied.value.reason == "unitManager"
    with pytest.raises(EmergencyAccessNotFoundError):
        h.emergency.get(ADMIN_P, folder_id, "emergency-x", CID)


# --- Opcoes da concessao (D1 do plano) ---


def test_OpcoesComPerfisSemAdminEUnidadesPeloNome(h: FolderHarness, folder_id: str) -> None:
    options = h.options.options(principal(FIN_MANAGER), folder_id, CID)

    assert [r.code for r in options.roles] == ["auditoria", "contabil"]
    assert [p.name for p in options.properties] == ["Hotel Centro", "Sede"]
    assert [s.name for s in options.properties[1].sectors] == ["Financeiro", "RH"]


def test_OpcoesSoParaOResponsavel(h: FolderHarness, folder_id: str) -> None:
    with pytest.raises(FolderAccessDeniedError) as denied:
        h.options.options(principal(AUDITOR), folder_id, CID)

    assert denied.value.reason == "unitManager"


@pytest.mark.parametrize("down", ["users", "organization"])
def test_OpcoesComFonteForaRespondem503(h: FolderHarness, folder_id: str, down: str) -> None:
    getattr(h, down).down = True

    with pytest.raises((AccessSourceUnavailableError, DirectoryUnavailableError)):
        h.options.options(principal(FIN_MANAGER), folder_id, CID)


# --- Aviso aos responsaveis (FR-018; T100) ---


def _owner(h: FolderHarness, folder_id: str) -> tuple[str, str | None]:
    owner = h.folders.get_folder(folder_id).owner
    return (owner.property_id, owner.sector_id)


def test_US5c2_AbrirAvisaOsResponsaveisDaUnidadeDona(h: FolderHarness, folder_id: str) -> None:
    h.organization.unit_managers[_owner(h, folder_id)] = ("manager-1", "manager-2")

    view = h.emergency.open(ADMIN_P, folder_id, "Arquivo corrompido", CID)

    (event,) = h.folders.notifications
    assert event.type == "files.emergencyAccessOpened"
    assert event.item_id == view.access.emergency_id
    assert [item.user_id for item in event.recipients] == ["manager-1", "manager-2"]
    assert event.params["folderId"] == folder_id
    # 1 hora de diferenca, no fuso do SURA; o motivo nao vai no aviso.
    assert event.params["openedTime"] != event.params["expiresTime"]
    assert "Arquivo corrompido" not in str(event.to_payload())


def test_US5c2_UnidadeSemResponsavelAbreSemDestinatario(h: FolderHarness, folder_id: str) -> None:
    view = h.emergency.open(ADMIN_P, folder_id, "Motivo", CID)

    assert view.active is True
    assert h.folders.notifications == []


def test_SC004_SemEstruturaAAberturaERecusadaENadaEGravado(
    h: FolderHarness, folder_id: str
) -> None:
    before = len(h.audit.events)

    def down(*args):
        raise DirectoryUnavailableError("org-api")

    h.organization.get_unit_managers = down

    with pytest.raises(AccessSourceUnavailableError):
        h.emergency.open(ADMIN_P, folder_id, "Motivo", CID)

    assert h.folders.list_active_emergencies(ADMIN, h.now) == ()
    assert len(h.audit.events) == before
