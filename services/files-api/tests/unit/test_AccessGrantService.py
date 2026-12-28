"""Concessoes da pasta e do arquivo (SPEC-002 US2 e US3; T057, T058 e T075; ADR-054)."""

from __future__ import annotations

from datetime import timedelta

import pytest
from folder_harness import (
    AUDITOR,
    CID,
    FIN_MANAGER,
    HQ,
    HR,
    HR_MANAGER,
    START,
    FolderHarness,
    individual,
    principal,
    role,
    unit,
)

from files_api.application.errors import (
    AccessGrantAlreadyExistsError,
    FolderAccessDeniedError,
    InvalidFileInputError,
)
from files_api.domain.access_audit import AccessAuditCategory
from files_api.domain.file import FileAccessMode

MANAGER = principal(FIN_MANAGER)


@pytest.fixture
def h() -> FolderHarness:
    return FolderHarness()


@pytest.fixture
def folder_id(h: FolderHarness) -> str:
    return h.create_folder().folder.folder_id


def _sees(h: FolderHarness, user: str, folder_id: str) -> bool:
    try:
        h.folder_service.get(principal(user), folder_id, CID)
    except FolderAccessDeniedError:
        return False
    return True


# --- US2: perfil e unidade ---


@pytest.mark.parametrize("grant", [role("auditoria"), unit(HQ, HR), unit(HQ)])
def test_US2c1_ConcessaoAPerfilOuUnidadeDaAcesso(h: FolderHarness, folder_id: str, grant) -> None:
    assert not _sees(h, AUDITOR, folder_id)

    view = h.grants.create_folder_grant(MANAGER, folder_id, grant, CID)

    assert _sees(h, AUDITOR, folder_id)
    assert view.grant.granted_by_id == FIN_MANAGER
    assert h.history_actions(folder_id) == ["folderCreated", "grantCreated"]
    event = h.audit.events[-1]
    assert (event.action.value, event.category) == (
        "access_grant_created",
        AccessAuditCategory.REGISTRATION_CHANGES,
    )


def test_NomesDaConcessaoVemDosDiretorios(h: FolderHarness, folder_id: str) -> None:
    by_role = h.grants.create_folder_grant(MANAGER, folder_id, role("auditoria"), CID)
    by_unit = h.grants.create_folder_grant(MANAGER, folder_id, unit(HQ, HR), CID)

    assert by_role.role_name == "Auditoria"
    assert (by_unit.property_name, by_unit.sector_name) == ("Sede", "RH")


def test_ConcessaoRepetidaERecusada(h: FolderHarness, folder_id: str) -> None:
    h.grants.create_folder_grant(MANAGER, folder_id, role("auditoria"), CID)

    with pytest.raises(AccessGrantAlreadyExistsError):
        h.grants.create_folder_grant(MANAGER, folder_id, role("auditoria"), CID)


def test_US2c2_RetiradaTiraOAcessoDeQuemSoTinhaPorEla(h: FolderHarness, folder_id: str) -> None:
    by_role = h.grants.create_folder_grant(MANAGER, folder_id, role("auditoria"), CID)

    h.grants.delete_folder_grant(MANAGER, folder_id, by_role.grant.grant_id, CID)

    assert not _sees(h, AUDITOR, folder_id)
    assert _sees(h, FIN_MANAGER, folder_id)
    assert h.audit_actions()[-1] == "access_grant_revoked"
    # Retirar de novo nao faz nada (204 idempotente).
    h.grants.delete_folder_grant(MANAGER, folder_id, by_role.grant.grant_id, CID)
    assert h.audit_actions().count("access_grant_revoked") == 1


def test_US2c2_QuemTemOutroCaminhoContinuaAcessando(h: FolderHarness, folder_id: str) -> None:
    by_role = h.grants.create_folder_grant(MANAGER, folder_id, role("auditoria"), CID)
    h.grants.create_folder_grant(MANAGER, folder_id, unit(HQ, HR), CID)

    h.grants.delete_folder_grant(MANAGER, folder_id, by_role.grant.grant_id, CID)

    assert _sees(h, AUDITOR, folder_id)


def test_US2c3_QuemNaoEResponsavelSoVeAsConcessoes(h: FolderHarness, folder_id: str) -> None:
    granted = h.grants.create_folder_grant(MANAGER, folder_id, role("auditoria"), CID)

    view = h.grants.get_folder_access(principal(AUDITOR), folder_id, CID)

    assert view.can_manage_access is False
    assert [g.grant.grant_id for g in view.grants] == [granted.grant.grant_id]
    for attempt in (
        lambda: h.grants.create_folder_grant(principal(AUDITOR), folder_id, unit(HQ), CID),
        lambda: h.grants.delete_folder_grant(
            principal(AUDITOR), folder_id, granted.grant.grant_id, CID
        ),
    ):
        with pytest.raises(FolderAccessDeniedError) as denied:
            attempt()
        assert denied.value.reason == "unitManager"


def test_US2c4_ResponsavelDeOutroSetorNaoGere(h: FolderHarness, folder_id: str) -> None:
    with pytest.raises(FolderAccessDeniedError) as denied:
        h.grants.create_folder_grant(principal(HR_MANAGER), folder_id, role("auditoria"), CID)

    assert denied.value.reason == "unitManager"


def test_US2c6_ConcessaoNaPastaNaoAlcancaASubpasta(h: FolderHarness, folder_id: str) -> None:
    child = h.create_folder("Notas", parent_id=folder_id).folder
    h.grants.create_folder_grant(MANAGER, folder_id, unit(HQ, HR), CID)

    assert _sees(h, AUDITOR, folder_id)
    assert not _sees(h, AUDITOR, child.folder_id)


@pytest.mark.parametrize(
    ("grant", "field"),
    [
        (role("admin"), "roleCode"),
        (unit("property-nao-existe"), "propertyId"),
    ],
)
def test_DestinoInvalidoNaoCriaNada(h: FolderHarness, folder_id: str, grant, field: str) -> None:
    with pytest.raises(InvalidFileInputError) as invalid:
        h.grants.create_folder_grant(MANAGER, folder_id, grant, CID)

    assert invalid.value.field == field
    assert h.folders.list_grants(folder_id=folder_id) == ()


# --- US3: individual ---


def test_US3c1_IndividualAteAValidadeComMotivoNaAuditoria(h: FolderHarness, folder_id: str) -> None:
    until = h.now + timedelta(days=7)

    view = h.grants.create_folder_grant(
        MANAGER, folder_id, individual(AUDITOR, "  Auditoria externa ", until), CID
    )

    assert _sees(h, AUDITOR, folder_id)
    assert view.grant.reason == "Auditoria externa"
    assert view.user_name == "Carla"
    event = h.audit.events[-1]
    assert event.category is AccessAuditCategory.EXCEPTIONAL_FILE_ACCESS
    assert event.details["reason"] == "Auditoria externa"
    # A individual vai so para a auditoria, sem historico (ADR-054, item 10).
    assert h.history_actions(folder_id) == ["folderCreated"]


@pytest.mark.parametrize(
    ("reason", "delta", "field"),
    [(None, timedelta(days=1), "reason"), ("  ", timedelta(days=1), "reason"),
     ("Motivo", None, "expiresAt"), ("Motivo", timedelta(seconds=-1), "expiresAt")],
)
def test_US3c2_SemMotivoOuValidadeFuturaNadaECriado(
    h: FolderHarness, folder_id: str, reason, delta, field: str
) -> None:
    until = h.now + delta if delta is not None else None

    with pytest.raises(InvalidFileInputError) as invalid:
        h.grants.create_folder_grant(MANAGER, folder_id, individual(AUDITOR, reason, until), CID)

    assert invalid.value.field == field
    assert h.folders.list_grants(folder_id=folder_id) == ()


def test_US3c3_DepoisDaValidadeNegadoEVencidoNaTela(h: FolderHarness, folder_id: str) -> None:
    h.grants.create_folder_grant(
        MANAGER, folder_id, individual(AUDITOR, "Auditoria", h.now + timedelta(hours=2)), CID
    )

    h.advance(timedelta(hours=2))

    assert not _sees(h, AUDITOR, folder_id)
    listing = h.folder_service.list(principal(AUDITOR), None, None, 1, 20, CID)
    assert listing.page.total_items == 0
    view = h.grants.get_folder_access(MANAGER, folder_id, CID)
    assert [g.expired for g in view.grants] == [True]
    # Depois de vencida, conceder de novo a mesma pessoa e permitido.
    h.grants.create_folder_grant(
        MANAGER, folder_id, individual(AUDITOR, "Nova", h.now + timedelta(days=1)), CID
    )
    assert _sees(h, AUDITOR, folder_id)


def test_US3c4_RetiradaAntesDoVencimentoTerminaNaHora(h: FolderHarness, folder_id: str) -> None:
    granted = h.grants.create_folder_grant(
        MANAGER, folder_id, individual(AUDITOR, "Auditoria", h.now + timedelta(days=7)), CID
    )

    h.grants.delete_folder_grant(MANAGER, folder_id, granted.grant.grant_id, CID)

    assert not _sees(h, AUDITOR, folder_id)
    event = h.audit.events[-1]
    assert (event.action.value, event.category) == (
        "individual_access_revoked",
        AccessAuditCategory.EXCEPTIONAL_FILE_ACCESS,
    )


def test_UsuarioDesconhecidoNaoRecebeConcessao(h: FolderHarness, folder_id: str) -> None:
    with pytest.raises(InvalidFileInputError) as invalid:
        h.grants.create_folder_grant(
            MANAGER, folder_id, individual("user-x", "Motivo", h.now + timedelta(days=1)), CID
        )

    assert invalid.value.field == "userId"


# --- US2-c7: acesso proprio do arquivo (M2 a M4) ---


def _file_access(h: FolderHarness, folder_id: str, file_id: str, mode: FileAccessMode):
    return h.grants.set_file_access_mode(MANAGER, folder_id, file_id, mode, CID)


def test_US2c7_TrocaParaProprioCopiaAsVigentes(h: FolderHarness, folder_id: str) -> None:
    h.grants.create_folder_grant(MANAGER, folder_id, role("auditoria"), CID)
    h.grants.create_folder_grant(MANAGER, folder_id, unit(HQ, HR), CID)
    h.grants.create_folder_grant(
        MANAGER, folder_id, individual(HR_MANAGER, "Ferias", h.now + timedelta(days=3)), CID
    )
    h.grants.create_folder_grant(
        MANAGER, folder_id, individual(FIN_MANAGER, "Vence", h.now + timedelta(hours=1)), CID
    )
    h.advance(timedelta(hours=1))
    record = h.put_file(folder_id)

    view = _file_access(h, folder_id, record.file_id, FileAccessMode.OWN)

    assert view.record.access_mode is FileAccessMode.OWN
    copied = sorted(
        (g.grant.grant_type.value, g.grant.reason, g.grant.expires_at) for g in view.grants
    )
    assert copied == sorted(
        [
            ("role", None, None),
            ("propertySector", None, None),
            ("user", "Ferias", START + timedelta(days=3)),
        ]
    )
    # Ninguem perde o acesso so pela troca.
    assert h.query.get(principal(AUDITOR), record.file_id, CID).record.file_id == record.file_id
    assert h.history_actions(folder_id)[-1] == "fileAccessModeChanged"
    assert "file_access_mode_changed" in h.audit_actions()


def test_MudancaNaPastaNaoAlcancaOArquivoProprio(h: FolderHarness, folder_id: str) -> None:
    by_role = h.grants.create_folder_grant(MANAGER, folder_id, role("auditoria"), CID)
    record = h.put_file(folder_id)
    view = _file_access(h, folder_id, record.file_id, FileAccessMode.OWN)

    h.grants.delete_folder_grant(MANAGER, folder_id, by_role.grant.grant_id, CID)
    assert h.query.get(principal(AUDITOR), record.file_id, CID)

    h.grants.delete_file_grant(MANAGER, folder_id, record.file_id, view.grants[0].grant.grant_id, CID)
    with pytest.raises(FolderAccessDeniedError):
        h.query.get(principal(AUDITOR), record.file_id, CID)


def test_VoltarAPastaRetiraAsConcessoesDoArquivo(h: FolderHarness, folder_id: str) -> None:
    record = h.put_file(folder_id)
    _file_access(h, folder_id, record.file_id, FileAccessMode.OWN)
    h.grants.create_file_grant(MANAGER, folder_id, record.file_id, role("auditoria"), CID)

    view = _file_access(h, folder_id, record.file_id, FileAccessMode.FOLDER)

    assert view.record.access_mode is FileAccessMode.FOLDER and view.grants == ()
    with pytest.raises(FolderAccessDeniedError):
        h.query.get(principal(AUDITOR), record.file_id, CID)
    details = h.folders.list_history(folder_id)[-1].details
    assert (details["previousMode"], details["mode"]) == ("own", "folder")


def test_OModoAtualNaoGravaNada(h: FolderHarness, folder_id: str) -> None:
    record = h.put_file(folder_id)
    before = h.audit_actions()

    _file_access(h, folder_id, record.file_id, FileAccessMode.FOLDER)

    assert h.audit_actions() == before


def test_ConcessaoNoArquivoSoComAcessoProprio(h: FolderHarness, folder_id: str) -> None:
    record = h.put_file(folder_id)

    with pytest.raises(InvalidFileInputError) as invalid:
        h.grants.create_file_grant(MANAGER, folder_id, record.file_id, role("auditoria"), CID)

    assert invalid.value.field == "mode"
