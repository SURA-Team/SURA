"""Cliente de `publishNotifications` e espera entre tentativas (SPEC-040, T080; D3)."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sura_common.notifications import (
    NotificationEvent,
    NotificationRecipient,
    PublishOutcome,
)

from users_api.application.notification_outbox import retry_delay
from users_api.infrastructure.clients.notifications_api_publisher import (
    build_notifications_publisher,
)
from users_api.settings import UsersSettings, load_users_settings

EVENT = NotificationEvent(
    event_key="cancelamento-1",
    type="users.invitationCancelled",
    occurred_at=datetime(2026, 12, 14, 12, 0, tzinfo=UTC),
    recipients=(NotificationRecipient("quem-convidou"),),
    item_id="convidado",
    params={"invitedEmail": "convidado@exemplo.com", "reason": "sector_inactivated"},
)


def _settings() -> UsersSettings:
    return UsersSettings(notifications_api_base_url="http://notificacoes:8060/api/v1")


def test_PublicaNoCaminhoDoContratoERecebeOResultado() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(
            202,
            json={
                "success": True,
                "data": {"results": [{"eventKey": "cancelamento-1", "outcome": "accepted"}]},
            },
        )

    publisher = build_notifications_publisher(_settings(), httpx.MockTransport(handler))

    results = publisher.publish([EVENT], "corr-1")

    assert [result.outcome for result in results] == [PublishOutcome.ACCEPTED]
    request = seen[0]
    assert request.method == "POST"
    assert str(request.url) == "http://notificacoes:8060/api/v1/notifications/events"
    assert request.headers["X-Correlation-ID"] == "corr-1"
    assert json.loads(request.content)["events"][0]["eventKey"] == "cancelamento-1"


def test_TempoEsgotadoERedeViramFalhaTemporaria() -> None:
    def timeout(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("tempo esgotado", request=request)

    def network(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("sem rede", request=request)

    for handler, code in ((timeout, "timeout"), (network, "network_error")):
        publisher = build_notifications_publisher(_settings(), httpx.MockTransport(handler))
        [result] = publisher.publish([EVENT])
        assert result.outcome is PublishOutcome.RETRY
        assert result.error_code == code


def test_RespostaSemJsonViraFalhaTemporaria() -> None:
    publisher = build_notifications_publisher(
        _settings(), httpx.MockTransport(lambda request: httpx.Response(502, text="<html>"))
    )

    [result] = publisher.publish([EVENT])

    assert result.outcome is PublishOutcome.RETRY
    assert result.status_code == 502


@pytest.mark.parametrize(
    ("attempts", "seconds"),
    [(1, 5), (2, 10), (3, 20), (6, 160), (7, 300), (50, 300)],
)
def test_EsperaVaiDe5SegundosA5Minutos(attempts: int, seconds: int) -> None:
    assert retry_delay(attempts) == timedelta(seconds=seconds)


def test_LeOServicoDeNotificacoes() -> None:
    defaults = load_users_settings({})
    assert defaults.notifications_api_base_url == "http://localhost:8060/api/v1"
    assert defaults.notifications_api_timeout_seconds == 3.0

    settings = load_users_settings(
        {
            "NOTIFICATIONS_API_BASE_URL": "http://notifications-api:8060/api/v1",
            "NOTIFICATIONS_API_TIMEOUT_SECONDS": "1.5",
        }
    )
    assert settings.notifications_api_base_url == "http://notifications-api:8060/api/v1"
    assert settings.notifications_api_timeout_seconds == 1.5

    with pytest.raises(ValueError, match="NOTIFICATIONS_API_TIMEOUT_SECONDS"):
        load_users_settings({"NOTIFICATIONS_API_TIMEOUT_SECONDS": "0"})
