"""Evento de seguranca da quarentena no log estruturado (ADR-008, TASK-ARQ-002)."""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime

from files_api.domain.file import RejectionReason
from files_api.domain.security_event import FileSecurityEvent
from files_api.infrastructure.audit import (
    StructuredLogSecurityEventLog,
    build_security_event_log_record,
)

EVENT = FileSecurityEvent(
    file_id="file-1",
    user_id="user-1",
    reason=RejectionReason.MALWARE_DETECTED,
    occurred_at=datetime(2026, 10, 14, 12, 0, tzinfo=UTC),
)


def test_RegistraOFatoOUsuarioEOMotivoNaCategoriaDeSeguranca() -> None:
    record = build_security_event_log_record(EVENT, env="local")

    assert record["category"] == "security"
    assert record["action"] == "file_removed_by_scan"
    assert record["resourceType"] == "file"
    assert record["resourceId"] == "file-1"
    assert record["userId"] == "user-1"
    assert record["result"] == "failure"
    assert record["metadata"] == {"reason": "malware_detected"}
    assert record["occurredAt"] == "2026-10-14T12:00:00+00:00"


# Criterio: nenhum evento de auditoria contem o conteudo do arquivo.


def test_EventoNaoTemCampoParaConteudoNomeOuChave() -> None:
    record = build_security_event_log_record(EVENT, env="local")
    serialized = json.dumps(record)

    assert not {"content", "body", "name", "storageKey", "bytes"} & set(record)
    assert set(record["metadata"]) == {"reason"}
    assert ".reprocessado" not in serialized


def test_EscreveUmaLinhaJsonPorEvento() -> None:
    lines: list[str] = []

    class Capture(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            lines.append(record.getMessage())

    logger = logging.getLogger("teste.files_api.audit")
    logger.handlers.clear()
    logger.propagate = False
    logger.addHandler(Capture())

    StructuredLogSecurityEventLog(env="local", logger=logger).record(EVENT)

    assert len(lines) == 1
    assert json.loads(lines[0])["resourceId"] == "file-1"
