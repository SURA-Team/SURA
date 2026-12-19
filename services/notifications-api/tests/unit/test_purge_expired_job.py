"""Rotina diaria `notifications-purge` (SPEC-040, T109; D15).

Uma linha JSON com o corte e as contagens, sem identificar avisos nem pessoas; codigo de
saida 1 com a configuracao invalida (nada e apagado) ou com a passagem interrompida.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime

import pytest

from notifications_api.application.purge_expired import PurgeExpired, PurgeReport
from notifications_api.jobs import purge_expired
from notifications_api.settings import NotificationsSettings

CUTOFF = datetime(2026, 11, 14, 12, 0, tzinfo=UTC)


class Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(record.getMessage())


class StubPurge:
    def __init__(self, report: PurgeReport | None = None, error: Exception | None = None) -> None:
        self.report = report
        self.error = error
        self.runs = 0

    def run(self) -> PurgeReport:
        self.runs += 1
        if self.error is not None:
            raise self.error
        assert self.report is not None
        return self.report


def _logger() -> tuple[logging.Logger, Capture]:
    logger = logging.getLogger("teste.purge_expired")
    logger.handlers.clear()
    capture = Capture()
    logger.addHandler(capture)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger, capture


def _settings() -> NotificationsSettings:
    return NotificationsSettings(sura_env="test")


def test_passagem_registra_o_resumo_e_sai_com_zero() -> None:
    logger, capture = _logger()
    report = PurgeReport(
        cutoff=CUTOFF,
        retention_days=30,
        notifications_deleted=4,
        events_deleted=5,
        devices_deleted=2,
        duration_seconds=0.25,
    )

    code = purge_expired.main(StubPurge(report), logger, _settings)  # type: ignore[arg-type]

    assert code == 0
    [line] = capture.lines
    record = json.loads(line)
    assert record["eventType"] == "notifications_purge_finished"
    assert record["level"] == "INFO"
    assert record["cutoff"] == CUTOFF.isoformat()
    assert record["retentionDays"] == 30
    assert (record["notificationsDeleted"], record["eventsDeleted"], record["devicesDeleted"]) == (
        4,
        5,
        2,
    )
    assert record["durationMs"] == 250
    assert record["correlationId"]


def test_configuracao_invalida_nao_apaga_e_sai_com_um() -> None:
    logger, capture = _logger()
    purge = StubPurge(error=AssertionError("nao deveria rodar"))

    def invalid() -> NotificationsSettings:
        raise ValueError("NOTIFICATIONS_RETENTION_DAYS deve ser um inteiro positivo.")

    code = purge_expired.main(purge, logger, invalid)  # type: ignore[arg-type]

    assert code == 1
    assert purge.runs == 0
    record = json.loads(capture.lines[0])
    assert record["eventType"] == "notifications_purge_failed"
    assert "NOTIFICATIONS_RETENTION_DAYS" in record["reason"]


def test_falha_na_passagem_sai_com_um_sem_detalhe_tecnico() -> None:
    logger, capture = _logger()

    code = purge_expired.main(
        StubPurge(error=RuntimeError("senha=segredo")), logger, _settings  # type: ignore[arg-type]
    )

    assert code == 1
    record = json.loads(capture.lines[0])
    assert record["eventType"] == "notifications_purge_failed"
    assert record["reason"] == "RuntimeError"
    assert "segredo" not in capture.lines[0]


@pytest.mark.parametrize(("retention", "batch"), [(0, 10), (30, 0)])
def test_prazo_ou_lote_invalido_e_recusado(retention: int, batch: int) -> None:
    with pytest.raises(ValueError):
        PurgeExpired(
            unit_of_work=None,  # type: ignore[arg-type]
            clock=lambda: CUTOFF,
            retention_days=retention,
            batch_size=batch,
        )
