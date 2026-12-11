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
