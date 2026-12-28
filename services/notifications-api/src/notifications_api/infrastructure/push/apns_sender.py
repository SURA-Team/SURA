"""Emissor do APNs, para o iPhone (SPEC-040, T049; D7 e D8).

HTTP/2 pelo `httpx` com o extra `http2`, e o token do provedor em JWT ES256, renovado a
cada 50 minutos (o APNs recusa token com mais de uma hora). Cada push leva:

- `apns-collapse-id` e `aps.thread-id`: a chave do cartao do grupo, com 64 bytes (D7);
- `aps.sound` so no primeiro aviso do grupo;
- `apns-expiration` de 24 horas: o aparelho desligado por dias nao recebe uma fila antiga.

429, 5xx, rede e tempo esgotado repetem ate 2 vezes na hora; depois, o push se perde.
410 e `BadDeviceToken` devolvem `TOKEN_REJECTED`, e o despacho apaga o aparelho.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import httpx

from notifications_api.domain.push import PushDevice, PushMessage, PushOutcome
from notifications_api.infrastructure.push.delivery_log import DeliveryLog
from notifications_api.infrastructure.push.jwt_signing import sign_es256
from notifications_api.settings import ApnsSettings

PRODUCTION_HOST = "https://api.push.apple.com"
SANDBOX_HOST = "https://api.sandbox.push.apple.com"
PUSH_TTL_SECONDS = 24 * 60 * 60
PROVIDER_TOKEN_LIFETIME_SECONDS = 50 * 60
MAX_RETRIES = 2
REJECTED_REASONS = frozenset({"BadDeviceToken", "Unregistered", "DeviceTokenNotForTopic"})
EXPIRED_PROVIDER_TOKEN = "ExpiredProviderToken"


class ApnsPushSender:
    def __init__(
        self,
        settings: ApnsSettings,
        client: httpx.Client,
        *,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        log: DeliveryLog | None = None,
        max_retries: int = MAX_RETRIES,
    ) -> None:
        self._settings = settings
        self._client = client
        self._clock = clock
        self._log = log or DeliveryLog("local")
        self._max_retries = max_retries
        self._provider_token: str | None = None
        self._provider_token_issued_at = 0.0

    @property
    def host(self) -> str:
        return SANDBOX_HOST if self._settings.use_sandbox else PRODUCTION_HOST

    def send(self, device: PushDevice, message: PushMessage) -> PushOutcome:
        url = f"{self.host}/3/device/{device.push_token}"
        body = build_apns_payload(message)
        status_code: int | None = None
        reason: str | None = None
        for attempt in range(self._max_retries + 1):
            headers = self._headers(message)
            try:
                response = self._client.post(url, json=body, headers=headers)
            except httpx.HTTPError as exc:
                status_code, reason = None, None
                self._log.warning(
                    "Falha temporaria no APNs",
                    eventType="push_provider_error",
                    platform="ios",
                    attempt=attempt + 1,
                    errorType=type(exc).__name__,
                    tokenRef=device.token_ref,
                )
                continue

            status_code = response.status_code
            if response.is_success:
                return PushOutcome.SENT
            reason = _reason(response)
            if status_code == 410 or reason in REJECTED_REASONS:
                return PushOutcome.TOKEN_REJECTED
            if reason == EXPIRED_PROVIDER_TOKEN:
                self._provider_token = None
                continue
            if status_code == 429 or status_code >= 500:
                continue
            break

        self._log.warning(
            "Push do APNs nao entregue",
            eventType="push_not_delivered",
            platform="ios",
            statusCode=status_code,
            providerReason=reason,
            tokenRef=device.token_ref,
        )
        return PushOutcome.FAILED

    def _headers(self, message: PushMessage) -> dict[str, str]:
        now = self._clock().timestamp()
        return {
            "authorization": f"bearer {self._token(now)}",
            "apns-topic": self._settings.bundle_id,
            "apns-push-type": "alert",
            "apns-priority": "10",
            "apns-expiration": str(int(now) + PUSH_TTL_SECONDS),
            "apns-collapse-id": message.card_key,
        }

    def _token(self, now: float) -> str:
        if (
            self._provider_token is None
            or now - self._provider_token_issued_at >= PROVIDER_TOKEN_LIFETIME_SECONDS
        ):
            self._provider_token = sign_es256(
                self._settings.private_key,
                self._settings.key_id,
                {"iss": self._settings.team_id, "iat": int(now)},
            )
            self._provider_token_issued_at = now
        return self._provider_token


def build_apns_payload(message: PushMessage) -> dict[str, Any]:
    """Corpo do APNs: `aps` com o alerta e o grupo, e os dados do toque ao lado."""

    aps: dict[str, Any] = {
        "alert": {"title": message.title, "body": message.body},
        "thread-id": message.card_key,
    }
    if message.with_sound:
        aps["sound"] = "default"
    return {"aps": aps, **dict(message.data)}


def _reason(response: httpx.Response) -> str | None:
    try:
        value = response.json().get("reason")
    except (ValueError, AttributeError):
        return None
    return value if isinstance(value, str) else None
