"""Emissor do FCM HTTP v1, para o Android (SPEC-040, T048; D7 e D8).

Pede o token OAuth com um JWT RS256 da conta de servico (assinado com `cryptography`) e o
guarda ate perto do vencimento. Cada push leva:

- `android.notification.tag`: a chave do cartao do grupo, que substitui o anterior (D7);
- `android.notification.channel_id`: o canal com som no primeiro aviso do grupo e o sem
  som nos seguintes, com os mesmos identificadores do aplicativo (`avisos` e
  `avisos-sem-som`);
- `android.ttl` de 24 horas: o aparelho desligado por dias nao recebe uma fila antiga.

429, 5xx, rede e tempo esgotado repetem ate 2 vezes na hora; depois, o push se perde.
`UNREGISTERED` devolve `TOKEN_REJECTED`, e o despacho apaga o aparelho.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import httpx

from notifications_api.domain.push import PushDevice, PushMessage, PushOutcome
from notifications_api.infrastructure.push.delivery_log import DeliveryLog
from notifications_api.infrastructure.push.jwt_signing import sign_rs256
from notifications_api.settings import FcmSettings

TOKEN_URL = "https://oauth2.googleapis.com/token"
SEND_URL = "https://fcm.googleapis.com/v1/projects/{project_id}/messages:send"
SCOPE = "https://www.googleapis.com/auth/firebase.messaging"
GRANT_TYPE = "urn:ietf:params:oauth:grant-type:jwt-bearer"
JWT_LIFETIME_SECONDS = 3600
# O token OAuth e renovado um minuto antes de vencer.
TOKEN_REFRESH_MARGIN_SECONDS = 60
PUSH_TTL = "86400s"
CHANNEL_WITH_SOUND = "avisos"
CHANNEL_SILENT = "avisos-sem-som"
MAX_RETRIES = 2
UNREGISTERED = "UNREGISTERED"


class FcmTokenError(Exception):
    """O Google nao emitiu o token OAuth do FCM."""


class FcmPushSender:
    def __init__(
        self,
        settings: FcmSettings,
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
        self._access_token: str | None = None
        self._access_token_expires_at = 0.0

    def send(self, device: PushDevice, message: PushMessage) -> PushOutcome:
        body = {"message": build_fcm_message(device.push_token, message)}
        url = SEND_URL.format(project_id=self._settings.project_id)
        status_code: int | None = None
        for attempt in range(self._max_retries + 1):
            try:
                token = self._token()
                response = self._client.post(
                    url, json=body, headers={"Authorization": f"Bearer {token}"}
                )
            except (httpx.HTTPError, FcmTokenError) as exc:
                status_code = None
                self._log.warning(
                    "Falha temporaria no FCM",
                    eventType="push_provider_error",
                    platform="android",
                    attempt=attempt + 1,
                    errorType=type(exc).__name__,
                    tokenRef=device.token_ref,
                )
                continue

            status_code = response.status_code
            if response.is_success:
                return PushOutcome.SENT
            if _is_unregistered(response):
                return PushOutcome.TOKEN_REJECTED
            if status_code == 401:
                # Token OAuth recusado: pede outro na proxima tentativa.
                self._access_token = None
                continue
            if status_code == 429 or status_code >= 500:
                continue
            break

        self._log.warning(
            "Push do FCM nao entregue",
            eventType="push_not_delivered",
            platform="android",
            statusCode=status_code,
            tokenRef=device.token_ref,
        )
        return PushOutcome.FAILED

    def _token(self) -> str:
        now = self._clock().timestamp()
        if self._access_token and now < self._access_token_expires_at:
            return self._access_token

        issued_at = int(now)
        assertion = sign_rs256(
            self._settings.private_key,
            {
                "iss": self._settings.client_email,
                "scope": SCOPE,
                "aud": TOKEN_URL,
                "iat": issued_at,
                "exp": issued_at + JWT_LIFETIME_SECONDS,
            },
        )
        response = self._client.post(
            TOKEN_URL, data={"grant_type": GRANT_TYPE, "assertion": assertion}
        )
        if not response.is_success:
            raise FcmTokenError(f"HTTP {response.status_code}")
        try:
            payload = response.json()
            token = str(payload["access_token"])
            expires_in = int(payload.get("expires_in", JWT_LIFETIME_SECONDS))
        except (ValueError, KeyError, TypeError) as exc:
            raise FcmTokenError("resposta invalida") from exc
        self._access_token = token
        self._access_token_expires_at = now + max(expires_in - TOKEN_REFRESH_MARGIN_SECONDS, 0)
        return token


def build_fcm_message(push_token: str, message: PushMessage) -> dict[str, Any]:
    """Corpo `message` do FCM HTTP v1 (data-model.md, "Conteudo do push")."""

    return {
        "token": push_token,
        "notification": {"title": message.title, "body": message.body},
        "data": dict(message.data),
        "android": {
            "ttl": PUSH_TTL,
            "priority": "high",
            "notification": {
                "tag": message.card_key,
                "channel_id": CHANNEL_WITH_SOUND if message.with_sound else CHANNEL_SILENT,
            },
        },
    }


def _is_unregistered(response: httpx.Response) -> bool:
    if response.status_code not in (400, 404):
        return False
    try:
        details = response.json()["error"].get("details", [])
    except (ValueError, KeyError, TypeError, AttributeError):
        return False
    return any(
        isinstance(detail, dict) and detail.get("errorCode") == UNREGISTERED
        for detail in details
    )
