"""Rotina do fim da emergencia e do vencimento da individual (SPEC-002 T076; R5 e T11).

Grava cada vencimento e cada fim uma vez so, marca a linha e nunca muda acesso.
"""

from __future__ import annotations

import json
import logging
from datetime import timedelta

import pytest
from folder_harness import (
    ADMIN,
    AUDITOR,
    CID,
    FIN_MANAGER,
    FolderHarness,
    individual,
    principal,
)

from files_api.application.access_expiration_audit import AccessExpirationAudit
from files_api.domain.access_audit import EXPIRATION_ROUTINE_ACTOR, AccessAuditCategory
from files_api.jobs.record_access_expirations import log_report


@pytest.fixture
def h() -> FolderHarness:
    return FolderHarness()


def _routine(h: FolderHarness) -> AccessExpirationAudit:
    return AccessExpirationAudit(h.folders, h.audit, clock=lambda: h.now)


def _ended(h: FolderHarness) -> list[str]:
    return [
        e.action.value
        for e in h.audit.events
        if e.action.value in {"individual_access_expired", "emergency_access_ended"}
    ]


def test_GravaCadaVencimentoECadaFimUmaVez(h: FolderHarness) -> None:
    folder_id = h.create_folder().folder.folder_id
    h.grants.create_folder_grant(
        principal(FIN_MANAGER),
        folder_id,
        individual(AUDITOR, "Auditoria", h.now + timedelta(minutes=30)),
        CID,
    )
    h.emergency.open(principal(ADMIN), folder_id, "Motivo", CID)

    assert _routine(h).run().expired_grants == 0
    h.advance(timedelta(hours=1))
    report = _routine(h).run()
    again = _routine(h).run()

    assert (report.expired_grants, report.ended_emergencies) == (1, 1)
    assert (again.expired_grants, again.ended_emergencies) == (0, 0)
    assert sorted(_ended(h)) == ["emergency_access_ended", "individual_access_expired"]
    for event in h.audit.events[-2:]:
        assert event.user_id == EXPIRATION_ROUTINE_ACTOR
        assert event.category is AccessAuditCategory.EXCEPTIONAL_FILE_ACCESS
        assert event.folder_id == folder_id
    grant = h.folders.list_grants(folder_id=folder_id)[0]
    assert grant.expiry_recorded_at == h.now


def test_RetiradaAntesDoVencimentoNaoEGravadaComoVencida(h: FolderHarness) -> None:
    folder_id = h.create_folder().folder.folder_id
    granted = h.grants.create_folder_grant(
        principal(FIN_MANAGER),
        folder_id,
        individual(AUDITOR, "Auditoria", h.now + timedelta(minutes=30)),
        CID,
    )
    h.grants.delete_folder_grant(principal(FIN_MANAGER), folder_id, granted.grant.grant_id, CID)
    h.advance(timedelta(hours=1))

    assert _routine(h).run().expired_grants == 0


def test_ARotinaNaoMudaAcesso(h: FolderHarness) -> None:
    folder_id = h.create_folder().folder.folder_id
    h.grants.create_folder_grant(
        principal(FIN_MANAGER),
        folder_id,
        individual(AUDITOR, "Auditoria", h.now + timedelta(days=1)),
        CID,
    )
    grants_before = h.folders.list_grants(folder_id=folder_id)

    _routine(h).run()

    assert h.folders.list_grants(folder_id=folder_id) == grants_before
    assert h.folder_service.get(principal(AUDITOR), folder_id, CID)


def test_ResumoSemNomeNemMotivo(caplog: pytest.LogCaptureFixture) -> None:
    from files_api.application.access_expiration_audit import ExpirationReport

    logger = logging.getLogger("teste.record_access_expirations")
    logger.setLevel(logging.INFO)
    with caplog.at_level(logging.INFO, logger=logger.name):
        log_report(ExpirationReport(expired_grants=2, ended_emergencies=1), "local", logger)

    record = json.loads(caplog.records[-1].getMessage())
    assert record["eventType"] == "access_expirations_recorded"
    assert (record["expiredGrantCount"], record["endedEmergencyCount"]) == (2, 1)
    assert "reason" not in record
