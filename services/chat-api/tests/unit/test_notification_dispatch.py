"""Publicação dos avisos do Chat, sem banco (SPEC-028, T037 e T038; pesquisa R4).

Esperas da repetição, recusa (400 ou 403) que repete devagar, publicação imediata que
nunca levanta, o caminho HTTP de `publishNotifications` e `CHAT_NOTIFICATIONS_API_URL`.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import httpx
from sura_common.notifications import (
    EventPublishResult,
    NotificationEvent,
    NotificationRecipient,
    PublishOutcome,
)

from chat_api.application.notification_publisher import (
    REJECTED_RETRY_DELAY,
    MessageNotifications,
    NotificationOutboxDispatcher,
    retry_delay,
)
from chat_api.application.ports.notifications import OutboxEntry
from chat_api.infrastructure.clients.notifications_api_publisher import (
    build_notifications_publisher,
)
from chat_api.settings import (
    DEFAULT_NOTIFICATIONS_API_URL,
    ChatSettings,
    load_chat_settings,
)

T0 = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)


def _event(key: str) -> NotificationEvent:
    return NotificationEvent(
        event_key=key,
        type="chat.message",
        occurred_at=T0,
        recipients=(NotificationRecipient("u-2", 2),),
        item_id="c-1",
        actor_id="u-1",
        params={"conversationType": "direct"},
    )


@dataclass
class FakeOutbox:
    entries: list[OutboxEntry]
    deleted: list[str] = field(default_factory=list)
    rescheduled: list[tuple[str, int, datetime, str | None]] = field(default_factory=list)

    def claim_due(self, now: datetime, lease_until: datetime, limit: int) -> list[OutboxEntry]:
        claimed, self.entries = self.entries[:limit], self.entries[limit:]
        return claimed

    def claim_keys(
        self, event_keys: Sequence[str], now: datetime, lease_until: datetime
    ) -> list[OutboxEntry]:
        return [e for e in self.entries if e.event.event_key in event_keys]

    def delete(self, entry_ids: Sequence[str]) -> None:
        self.deleted.extend(entry_ids)

    def reschedule(
        self, entry_id: str, attempts: int, next_attempt_at: datetime, last_error: str | None
    ) -> None:
        self.rescheduled.append((entry_id, attempts, next_attempt_at, last_error))

    def purge_created_before(self, cutoff: datetime) -> int:
        return 0


@dataclass
class Outcomes:
    by_key: dict[str, PublishOutcome]

    def publish(
        self, events: Sequence[NotificationEvent], correlation_id: str | None = None
    ) -> list[EventPublishResult]:
        return [
            EventPublishResult(e.event_key, self.by_key[e.event_key], "VALIDATION_ERROR", 400)
            for e in events
        ]


def _entry(key: str, attempts: int = 0) -> OutboxEntry:
    return OutboxEntry(f"id-{key}", _event(key), attempts, T0)


def test_espera_dobra_ate_5_minutos() -> None:
    assert [retry_delay(n).total_seconds() for n in (1, 2, 3, 7, 20)] == [5, 10, 20, 300, 300]


def test_aceito_sai_recusado_repete_devagar_e_falha_repete_logo() -> None:
    outbox = FakeOutbox([_entry("a"), _entry("b"), _entry("c", attempts=2)])
    publisher = Outcomes(
        {"a": PublishOutcome.ACCEPTED, "b": PublishOutcome.REJECTED, "c": PublishOutcome.RETRY}
    )

    report = NotificationOutboxDispatcher(outbox, publisher, clock=lambda: T0).run_pass()

    assert report.published == ["a"]
    assert outbox.deleted == ["id-a"]
    assert outbox.rescheduled == [
        ("id-b", 1, T0 + REJECTED_RETRY_DELAY, "VALIDATION_ERROR"),
        ("id-c", 3, T0 + timedelta(seconds=20), "VALIDATION_ERROR"),
    ]


@dataclass
class Log:
    failures: list[str] = field(default_factory=list)
    reports: int = 0

    def report(self, report: object, *, summary: bool) -> None:
        self.reports += 1

    def immediate_failed(self, error_type: str, correlation_id: str | None) -> None:
        self.failures.append(error_type)


class Broken:
    def publish_now(self, event_keys: Sequence[str], correlation_id: str | None = None) -> None:
        raise RuntimeError("banco fora")


def test_publicacao_imediata_nunca_levanta() -> None:
    log = Log()
    notifications = MessageNotifications(Broken(), lambda ids, c: {}, log)  # type: ignore[arg-type]

    notifications.publish_now(["k"], "corr")
    notifications.publish_now([], "corr")

    assert log.failures == ["RuntimeError"]


def test_cliente_chama_publish_notifications_sem_o_token_em_local() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        body = json.loads(request.content)
        results = [{"eventKey": e["eventKey"], "outcome": "accepted"} for e in body["events"]]
        return httpx.Response(202, json={"success": True, "data": {"results": results}})

    settings = ChatSettings(notifications_api_url="http://notificacoes:8060/api/v1")
    publisher = build_notifications_publisher(settings, transport=httpx.MockTransport(handler))

    [result] = publisher.publish([_event("k-1")], "corr-1")

    assert result.outcome is PublishOutcome.ACCEPTED
    assert str(seen[0].url) == "http://notificacoes:8060/api/v1/notifications/events"
    assert "authorization" not in seen[0].headers


def test_url_do_servico_de_notificacoes_vem_do_ambiente() -> None:
    assert load_chat_settings({}).notifications_api_url == DEFAULT_NOTIFICATIONS_API_URL
    loaded = load_chat_settings({"CHAT_NOTIFICATIONS_API_URL": "http://n:8060/api/v1"})
    assert loaded.notifications_api_url == "http://n:8060/api/v1"
