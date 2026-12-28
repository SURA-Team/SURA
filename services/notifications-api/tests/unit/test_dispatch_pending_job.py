"""Passagem `notifications-dispatch` (SPEC-040, T045; D4).

Uma linha JSON com o resumo da passagem, so com contagens, e codigo de saida 1 quando
Usuarios nao respondeu, para o laco do Compose registrar a falha e repetir.
"""

from __future__ import annotations

import json
import logging

from notifications_api.application.dispatch_notifications import DispatchReport
from notifications_api.jobs import dispatch_pending


class Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(record.getMessage())


class StubDispatcher:
    def __init__(self, report: DispatchReport) -> None:
        self.report = report
        self.correlation_ids: list[str | None] = []

    def run_pass(self, correlation_id: str | None = None) -> DispatchReport:
        self.correlation_ids.append(correlation_id)
        return self.report


def _logger() -> tuple[logging.Logger, Capture]:
    logger = logging.getLogger("teste.dispatch_pending")
    logger.handlers.clear()
    capture = Capture()
    logger.addHandler(capture)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger, capture


def test_passagem_registra_o_resumo_e_sai_com_zero() -> None:
    logger, capture = _logger()
    dispatcher = StubDispatcher(DispatchReport(processed_events=3, pushes_sent=2))

    code = dispatch_pending.main(dispatcher, logger)  # type: ignore[arg-type]

    assert code == 0
    [line] = capture.lines
    record = json.loads(line)
    assert record["eventType"] == "notifications_dispatch_finished"
    assert record["processedEvents"] == 3
    assert record["pushesSent"] == 2
    assert record["correlationId"] == dispatcher.correlation_ids[0]


def test_usuarios_fora_sai_com_um() -> None:
    logger, capture = _logger()
    dispatcher = StubDispatcher(DispatchReport(released_events=2, users_unavailable=True))

    assert dispatch_pending.main(dispatcher, logger) == 1  # type: ignore[arg-type]
    assert json.loads(capture.lines[0])["usersUnavailable"] is True
