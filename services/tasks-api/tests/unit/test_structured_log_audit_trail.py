"""Trilha de auditoria em JSON do tasks-api (SPEC-035, T021; ADR-008 e D12)."""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from typing import Any

from tasks_api.domain.audit import AuditAction, AuditEvent
from tasks_api.infrastructure.audit import InMemoryAuditTrail, StructuredLogAuditTrail

TITLE = "Conferir o estoque da despensa"
DESCRIPTION = "Faltam toalhas no 2o andar"


class Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.records: list[dict[str, Any]] = []
        self.raw: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.raw.append(record.getMessage())
        self.records.append(json.loads(record.getMessage()))


def _trail() -> tuple[StructuredLogAuditTrail, Capture]:
    capture = Capture()
    logger = logging.getLogger("tests.tasks.audit")
    logger.handlers = [capture]
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return StructuredLogAuditTrail(env="test", logger=logger), capture


def _created() -> AuditEvent:
    return AuditEvent(
        event_id="e-1",
        action=AuditAction.TASK_CREATED,
        resource_type="task",
        resource_id="t-1",
        user_id="u-1",
        correlation_id="corr-1",
        metadata={"assigneeId": "u-2", "reminder": False},
        created_at=datetime(2026, 12, 8, 12, 0, tzinfo=UTC),
    )


def test_evento_sai_em_json_com_a_correlacao() -> None:
    trail, capture = _trail()

    trail.record(_created())

    [record] = capture.records
    assert record["service"] == "tasks-api"
    assert record["eventType"] == "audit"
    assert record["category"] == "registration_changes"
    assert record["action"] == "TaskCreated"
    assert record["resourceType"] == "task"
    assert record["resourceId"] == "t-1"
    assert record["userId"] == "u-1"
    assert record["result"] == "success"
    assert record["correlationId"] == "corr-1"
    assert record["metadata"] == {"assigneeId": "u-2", "reminder": False}


def test_evento_nao_leva_titulo_nem_descricao() -> None:
    trail, capture = _trail()

    trail.record(_created())

    assert TITLE not in capture.raw[0]
    assert DESCRIPTION not in capture.raw[0]
    assert "title" not in capture.records[0]["metadata"]
    assert "description" not in capture.records[0]["metadata"]


def test_leitura_recusada_sai_como_seguranca_e_falha() -> None:
    trail, capture = _trail()

    trail.record(
        AuditEvent(
            event_id="e-2",
            action=AuditAction.TASK_ACCESS_DENIED,
            resource_type="task",
            resource_id="t-1",
            user_id="u-3",
            correlation_id="corr-2",
            success=False,
        )
    )

    [record] = capture.records
    assert record["category"] == "security"
    assert record["result"] == "failure"


def test_trilha_em_memoria_guarda_na_ordem() -> None:
    trail = InMemoryAuditTrail()
    first, second = _created(), _created()

    trail.record(first)
    trail.record(second)

    assert trail.list_events() == [first, second]
