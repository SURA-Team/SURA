"""Cliente de `publishNotifications`, publicacao imediata e log (SPEC-040, T093; D3)."""

from __future__ import annotations

import io
import json
import logging
from collections.abc import Sequence
from datetime import UTC, datetime

import httpx
import pytest
from sura_common.notifications import (
    EventPublishResult,
    NotificationEvent,
    NotificationRecipient,
    PublishOutcome,
)

from files_api.application.notification_outbox import (
    NotificationOutboxDispatcher,
    OutboxFailure,
    OutboxPassReport,
)
from files_api.infrastructure.clients.notifications_api_publisher import (
    build_notifications_publisher,
)
from files_api.infrastructure.immediate_notification_publisher import (
    ImmediateNotificationPublisher,
)
from files_api.infrastructure.notification_outbox_log import log_outbox_report
from files_api.settings import FilesSettings, load_files_settings

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
EVENT = NotificationEvent(
    event_key="file-1:released",
    type="files.fileReleased",
    occurred_at=NOW,
    recipients=(NotificationRecipient("user-1"),),
    item_id="file-1",
    params={"fileName": "Folha de pagamento.pdf"},
)


def _logger() -> tuple[logging.Logger, io.StringIO]:
    stream = io.StringIO()
    logger = logging.getLogger(f"teste.notificacoes.{id(stream)}")
    logger.handlers = [logging.StreamHandler(stream)]
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger, stream


def test_PublicaNoCaminhoDoContrato() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(
            202,
            json={
                "success": True,
                "data": {"results": [{"eventKey": "file-1:released", "outcome": "duplicate"}]},
            },
        )

    publisher = build_notifications_publisher(
        FilesSettings(notifications_api_base_url="http://notificacoes:8060/api/v1"),
        httpx.MockTransport(handler),
    )

    [result] = publisher.publish([EVENT])

    assert result.outcome is PublishOutcome.DUPLICATE
    assert str(seen[0].url) == "http://notificacoes:8060/api/v1/notifications/events"
    assert json.loads(seen[0].content)["events"][0]["params"] == {
        "fileName": "Folha de pagamento.pdf"
    }


def test_TempoEsgotadoViraFalhaTemporaria() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("tempo esgotado", request=request)

    publisher = build_notifications_publisher(FilesSettings(), httpx.MockTransport(handler))

    [result] = publisher.publish([EVENT])

    assert (result.outcome, result.error_code) == (PublishOutcome.RETRY, "timeout")


def test_LeOServicoDeNotificacoes() -> None:
    defaults = load_files_settings({})
    assert defaults.notifications_api_base_url == "http://localhost:8060/api/v1"
    assert defaults.notifications_api_timeout_seconds == 3.0

    settings = load_files_settings(
        {
            "NOTIFICATIONS_API_BASE_URL": "http://notifications-api:8060/api/v1",
            "NOTIFICATIONS_API_TIMEOUT_SECONDS": "2",
        }
    )
    assert settings.notifications_api_base_url == "http://notifications-api:8060/api/v1"
    assert settings.notifications_api_timeout_seconds == 2.0

    with pytest.raises(ValueError, match="NOTIFICATIONS_API_TIMEOUT_SECONDS"):
        load_files_settings({"NOTIFICATIONS_API_TIMEOUT_SECONDS": "-1"})


def test_PublicacaoImediataNuncaLevanta() -> None:
    class BrokenOutbox:
        def claim_keys(self, *args: object) -> list:
            raise ConnectionError("banco fora")

    class UnusedPublisher:
        def publish(
            self, events: Sequence[NotificationEvent], correlation_id: str | None = None
        ) -> list[EventPublishResult]:
            raise AssertionError("nao deveria publicar")

    logger, stream = _logger()
    dispatcher = NotificationOutboxDispatcher(BrokenOutbox(), UnusedPublisher())  # type: ignore[arg-type]

    ImmediateNotificationPublisher(dispatcher, env="test", logger=logger).publish_now(
        ["file-1:released"]
    )

    record = json.loads(stream.getvalue())
    assert record["eventType"] == "notification_outbox_immediate_failed"
    assert record["errorType"] == "ConnectionError"


def test_LogNaoTrazOConteudoDoAviso() -> None:
    failure = OutboxFailure(
        event_key="file-1:rejected",
        event_type="files.fileRejected",
        attempts=1,
        error_code="VALIDATION_ERROR",
        status_code=400,
        next_attempt_at=NOW,
    )
    report = OutboxPassReport(published=["file-2:released"], rejected=[failure], purged=2)
    logger, stream = _logger()

    log_outbox_report(report, env="test", logger=logger)

    lines = [json.loads(line) for line in stream.getvalue().splitlines()]
    assert [line["eventType"] for line in lines] == [
        "notification_outbox_rejected",
        "notification_outbox_pass_finished",
    ]
    assert lines[0]["level"] == "ERROR"
    assert lines[0]["errorCode"] == "VALIDATION_ERROR"
    assert lines[1]["publishedCount"] == 1
    assert lines[1]["purgedCount"] == 2
    assert "Folha de pagamento" not in stream.getvalue()
    assert "fileName" not in stream.getvalue()
