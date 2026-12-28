"""Testes do uso de cargo e das permissoes e acoes de auditoria do catalogo."""

from __future__ import annotations

from org_api.application.ports.job_title_usage_inspector import (
    JobTitleUsage,
    NoJobTitleUsageInspector,
)
from org_api.domain.audit import AuditAction
from org_api.domain.permissions import (
    JOB_TITLES_CREATE,
    JOB_TITLES_DELETE,
    JOB_TITLES_READ,
    JOB_TITLES_UPDATE,
    PERMISSION_CATALOG,
)


def test_CargoSemSetorNemOcupanteNaoEstaEmUso() -> None:
    assert not JobTitleUsage().is_in_use


def test_CargoListadoPorSetorEstaEmUso() -> None:
    assert JobTitleUsage(sectors_count=1).is_in_use


def test_CargoComOcupanteAtivoEstaEmUso() -> None:
    assert JobTitleUsage(linked_users_count=1).is_in_use


def test_ConvitePendenteSozinhoNaoColocaOCargoEmUsoParaExclusao() -> None:
    assert not JobTitleUsage(pending_invitations_count=2).is_in_use


def test_InspetorPadraoInformaQueNaoHaUso() -> None:
    assert NoJobTitleUsageInspector().inspect("job-title-1") == JobTitleUsage()


def test_CatalogoDePermissoesTemAsQuatroDoCargo() -> None:
    assert {
        JOB_TITLES_READ,
        JOB_TITLES_CREATE,
        JOB_TITLES_UPDATE,
        JOB_TITLES_DELETE,
    } <= set(PERMISSION_CATALOG)
    assert JOB_TITLES_READ == "structures.jobTitles.read"


def test_AcoesDeAuditoriaDoCargo() -> None:
    assert {action.value for action in AuditAction if action.name.startswith("JOB_TITLE")} == {
        "JobTitleCreated",
        "JobTitleUpdated",
        "JobTitleActivated",
        "JobTitleInactivated",
        "JobTitleDeleted",
        "JobTitleParentUpdated",
    }
