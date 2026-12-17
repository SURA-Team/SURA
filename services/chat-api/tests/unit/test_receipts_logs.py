"""Logs dos recibos (SPEC-025, T065; pesquisa R14; principios IV e V).

`chat_receipts_recorded`, `chat_receipts_failed` e `chat_realtime_receipts_fanout` saem em
JSON, com a correlacao, sem o texto da mensagem nem o identificador completo de conexao.
"""

from __future__ import annotations

import json
import logging
from contextlib import contextmanager

from chat_api.application.receipt_service import ReceiptService
from chat_api.infrastructure.realtime.realtime_log import RealtimeLog
from chat_api.infrastructure.receipt_log import ReceiptLog
from chat_api.infrastructure.request_status_reader import (
    ParticipationRequestStatusReader,
)

BODY = "texto sigiloso da mensagem"
CONNECTION_ID = "c0nexa0-0123456789abcdef0123456789abcdef"
CORRELATION_ID = "corr-025"


class Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(record.getMessage())


def _logger(name: str) -> tuple[logging.Logger, Capture]:
    capture = Capture()
    logger = logging.getLogger(name)
    logger.handlers = [capture]
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger, capture


def _records(capture: Capture) -> list[dict]:
    text = "\n".join(capture.lines)
    assert BODY not in text
    assert CONNECTION_ID not in text
    return [json.loads(line) for line in capture.lines]


class _BrokenUnitOfWork:
    @contextmanager
    def __call__(self):  # type: ignore[no-untyped-def]
        # O erro do banco pode trazer o texto; o log leva so o tipo do erro.
        raise RuntimeError(BODY)
        yield


def test_recibos_gravados_saem_em_json_com_a_correlacao() -> None:
    logger, capture = _logger("tests.chat.receipts.recorded")

    ReceiptLog(logger=logger).recorded(
        correlation_id=CORRELATION_ID, conversation_id="conv-1", origin="read", messages=3
    )

    [record] = _records(capture)
    assert record["eventType"] == "chat_receipts_recorded"
    assert record["correlationId"] == CORRELATION_ID
    assert (record["conversationId"], record["origin"], record["messages"]) == (
        "conv-1",
        "read",
        3,
    )


def test_falha_registra_so_o_tipo_do_erro() -> None:
    logger, capture = _logger("tests.chat.receipts.failed")
    service = ReceiptService(
        _BrokenUnitOfWork(),  # type: ignore[arg-type]
        ParticipationRequestStatusReader(),
        ReceiptLog(logger=logger),
    )

    assert service.confirm_delivery("u-2", "msg-1", CORRELATION_ID) is False

    [record] = _records(capture)
    assert record["eventType"] == "chat_receipts_failed"
    assert record["correlationId"] == CORRELATION_ID
    assert (record["origin"], record["errorType"]) == ("confirm", "RuntimeError")


def test_distribuicao_do_recibo_so_com_quantidades() -> None:
    logger, capture = _logger("tests.chat.receipts.fanout")

    RealtimeLog(logger=logger).receipts_fanout(
        correlation_id=CORRELATION_ID, conversation_id="conv-1", connections=2, failures=0
    )

    [record] = _records(capture)
    assert record["eventType"] == "chat_realtime_receipts_fanout"
    assert record["correlationId"] == CORRELATION_ID
    assert (record["connections"], record["failures"]) == (2, 0)
    assert "connection" not in record and "connectionId" not in record
