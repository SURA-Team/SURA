"""Execucao da rotina de orfaos pela linha de comando."""

from __future__ import annotations

import json
import logging

import pytest

from files_api.application.orphan_cleanup import (
    OrphanCleanupReport,
    OrphanRemovalFailure,
)
from files_api.jobs import remove_orphan_files


class _Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.records: list[dict] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(json.loads(record.getMessage()))


def _logger() -> tuple[logging.Logger, _Capture]:
    logger = logging.getLogger("teste.remove_orphan_files")
    logger.handlers.clear()
    logger.propagate = False
    logger.setLevel(logging.INFO)
    capture = _Capture()
    logger.addHandler(capture)
    return logger, capture


def test_RegistraCadaRemocaoCadaFalhaEOResumo() -> None:
    logger, capture = _logger()
    report = OrphanCleanupReport(
        removed=("file-1", "file-2"),
        failures=(OrphanRemovalFailure("file-3", "ConnectionError"),),
    )

    remove_orphan_files.log_report(report, env="local", logger=logger)

    events = [(record["eventType"], record.get("fileId")) for record in capture.records]
    assert events == [
        ("orphan_file_removed", "file-1"),
        ("orphan_file_removed", "file-2"),
        ("orphan_file_removal_failed", "file-3"),
        ("orphan_cleanup_finished", None),
    ]
    summary = capture.records[-1]
    assert summary["level"] == "WARNING"
    assert summary["service"] == "files-api"
    assert summary["removedCount"] == 2
    assert summary["failedCount"] == 1
    assert capture.records[2]["errorType"] == "ConnectionError"


def test_ResumoSemFalhaEInformativo() -> None:
    logger, capture = _logger()

    remove_orphan_files.log_report(OrphanCleanupReport((), ()), env="local", logger=logger)

    assert capture.records == [
        {
            **capture.records[0],
            "level": "INFO",
            "eventType": "orphan_cleanup_finished",
            "removedCount": 0,
            "failedCount": 0,
        }
    ]


def test_ExecucaoSemOrfaosTerminaComSucesso(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FILES_REPOSITORY_BACKEND", "memory")
    monkeypatch.setenv("S3_BUCKET_ARQUIVOS", "sura-arquivos-local")
    monkeypatch.setenv("S3_BUCKET_QUARENTENA", "sura-quarentena-local")
    monkeypatch.setenv("S3_ENDPOINT_URL", "http://localhost:9000")

    assert remove_orphan_files.main() == 0


def test_ExecucaoSemBucketFalhaAntesDeComecar(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FILES_REPOSITORY_BACKEND", "memory")
    monkeypatch.setenv("S3_BUCKET_QUARENTENA", "sura-quarentena-local")
    monkeypatch.delenv("S3_BUCKET_ARQUIVOS", raising=False)

    with pytest.raises(ValueError, match="S3_BUCKET_ARQUIVOS"):
        remove_orphan_files.main()


def test_ExecucaoSemBucketDeQuarentenaFalhaAntesDeComecar(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FILES_REPOSITORY_BACKEND", "memory")
    monkeypatch.setenv("S3_BUCKET_ARQUIVOS", "sura-arquivos-local")
    monkeypatch.delenv("S3_BUCKET_QUARENTENA", raising=False)

    with pytest.raises(ValueError, match="S3_BUCKET_QUARENTENA"):
        remove_orphan_files.main()
