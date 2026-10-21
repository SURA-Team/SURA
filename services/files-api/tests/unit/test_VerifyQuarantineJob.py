"""Execucao da verificacao da quarentena pela linha de comando (TASK-ARQ-002)."""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime, timedelta

import pytest
from image_samples import jpeg
from storage_fakes import InMemoryObjectStorage, file_record

from files_api.application.file_contents import FileContents
from files_api.application.quarantine import (
    QuarantineVerification,
    VerificationOutcome,
    VerificationReport,
)
from files_api.domain.file import FileContentType, FileStatus, RejectionReason
from files_api.infrastructure.images import PillowContentInspector, PillowJpegConverter
from files_api.infrastructure.repositories import InMemoryFileRepository
from files_api.infrastructure.scanning import (
    SimulatedMalwareScanner,
    SimulatedScanResult,
)
from files_api.jobs import verify_quarantine

NOW = datetime(2026, 10, 14, 12, 0, tzinfo=UTC)


class _Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.records: list[dict] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(json.loads(record.getMessage()))


def _logger() -> tuple[logging.Logger, _Capture]:
    logger = logging.getLogger("teste.verify_quarantine")
    logger.handlers.clear()
    logger.propagate = False
    logger.setLevel(logging.INFO)
    capture = _Capture()
    logger.addHandler(capture)
    return logger, capture


class _NoEvents:
    def record(self, event) -> None:
        pass


def _setup(result: SimulatedScanResult, clock):
    repository = InMemoryFileRepository()
    quarantine = InMemoryObjectStorage()
    verification = QuarantineVerification(
        repository=repository,
        contents=FileContents(quarantine=quarantine, released=InMemoryObjectStorage()),
        inspector=PillowContentInspector(),
        converter=PillowJpegConverter(),
        scanner=SimulatedMalwareScanner(result),
        security_events=_NoEvents(),
        clock=clock,
    )
    return repository, quarantine, verification


def test_PassagemVerificaOsEnviosConcluidosEEsperaOsDemais() -> None:
    repository, quarantine, verification = _setup(SimulatedScanResult.APPROVE, lambda: NOW)
    repository.save(file_record("file-enviado", FileContentType.JPEG, created_at=NOW))
    repository.save(file_record("file-pendente", FileContentType.JPEG, created_at=NOW))
    quarantine.write("file-enviado", jpeg(), "image/jpeg")

    report = verify_quarantine.run_pass(verification, repository)

    assert [(r.file_id, r.released) for r in report.verified] == [("file-enviado", True)]
    assert report.waiting_upload == 1
    assert repository.get_by_id("file-pendente").status is FileStatus.QUARANTINED


def test_PassagemRemoveQuemPassouDoPrazoDaVarredura() -> None:
    now = [NOW]
    repository, quarantine, verification = _setup(
        SimulatedScanResult.NO_RESPONSE, lambda: now[0]
    )
    repository.save(file_record("file-1", FileContentType.JPEG, created_at=NOW))
    quarantine.write("file-1", jpeg(), "image/jpeg")
    verify_quarantine.run_pass(verification, repository)

    now[0] = NOW + timedelta(minutes=16)
    report = verify_quarantine.run_pass(verification, repository)

    assert report.expired == ["file-1"]
    assert repository.get_by_id("file-1").status is FileStatus.REMOVED


def test_FalhaEmUmArquivoNaoInterrompeAPassagem() -> None:
    repository, quarantine, verification = _setup(SimulatedScanResult.APPROVE, lambda: NOW)
    repository.save(file_record("file-a", FileContentType.JPEG, created_at=NOW))
    repository.save(file_record("file-b", FileContentType.JPEG, created_at=NOW))
    quarantine.write("file-a", jpeg(), "image/jpeg")
    quarantine.write("file-b", jpeg(), "image/jpeg")
    original = verification.verify

    def flaky(file_id: str):
        if file_id == "file-a":
            raise ConnectionError("armazenamento indisponivel")
        return original(file_id)

    verification.verify = flaky

    report = verify_quarantine.run_pass(verification, repository)

    assert report.failures == [("file-a", "ConnectionError")]
    assert [r.file_id for r in report.verified] == ["file-b"]


def test_LogTrazSituacaoEMotivoSemConteudo() -> None:
    logger, capture = _logger()
    report = verify_quarantine.QuarantinePassReport(
        verified=[
            VerificationReport("file-1", VerificationOutcome.SCAN_REQUESTED, released=True),
            VerificationReport(
                "file-2", VerificationOutcome.REJECTED, RejectionReason.CONTENT_MISMATCH
            ),
            VerificationReport("file-3", VerificationOutcome.ALREADY_HANDLED),
        ],
        waiting_upload=2,
        expired=["file-4"],
        failures=[("file-5", "ConnectionError")],
    )

    verify_quarantine.log_report(report, env="local", logger=logger)

    events = [(r["eventType"], r.get("fileId")) for r in capture.records]
    assert events == [
        ("quarantine_file_verified", "file-1"),
        ("quarantine_file_verified", "file-2"),
        ("quarantine_scan_expired", "file-4"),
        ("quarantine_verification_failed", "file-5"),
        ("quarantine_pass_finished", None),
    ]
    assert capture.records[1]["reason"] == "content_mismatch"
    assert capture.records[-1]["verifiedCount"] == 2
    assert capture.records[-1]["waitingUploadCount"] == 2
    assert capture.records[-1]["level"] == "WARNING"


def test_ExecucaoSemArquivosTerminaComSucesso(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FILES_REPOSITORY_BACKEND", "memory")
    monkeypatch.setenv("S3_BUCKET_ARQUIVOS", "sura-arquivos-local")
    monkeypatch.setenv("S3_BUCKET_QUARENTENA", "sura-quarentena-local")
    monkeypatch.setenv("S3_ENDPOINT_URL", "http://localhost:9000")

    assert verify_quarantine.main() == 0
