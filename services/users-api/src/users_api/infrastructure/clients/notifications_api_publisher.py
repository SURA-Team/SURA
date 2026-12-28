"""Cliente de `publishNotifications`, do Servico de Notificacoes (SPEC-040, D3).

O `NotificationPublisher` do sura-common monta o corpo, pede o token de servico de
`usuarios` para `notificacoes` (ADR-031), envia em lotes de ate 100 e interpreta a
resposta. Aqui fica so a chamada HTTP, com o tempo limite de 3 segundos. Sem retentativa
nem circuit breaker: quem repete e a rotina do pedido de envio.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import httpx
from sura_common.notifications import (
    NotificationPublisher,
    PublishHttpResponse,
    PublishTransportError,
    SendPublishRequest,
)
from sura_common.service_auth import ServiceTokenProvider

from users_api.infrastructure.clients.service_token import build_service_token_provider
from users_api.settings import UsersSettings


def build_publish_request(client: httpx.Client) -> SendPublishRequest:
    """`POST` no caminho relativo a `NOTIFICATIONS_API_BASE_URL`."""

    def send(
        path: str,
        body: Mapping[str, Any],
        headers: Mapping[str, str],
        timeout: float,
    ) -> PublishHttpResponse:
        try:
            response = client.post(
                path, json=dict(body), headers=dict(headers), timeout=timeout
            )
        except httpx.TimeoutException:
            raise PublishTransportError(timeout=True) from None
        except httpx.HTTPError:
            raise PublishTransportError() from None

        try:
            payload = response.json()
        except ValueError:
            payload = None
        return PublishHttpResponse(status_code=response.status_code, body=payload)

    return send


def build_notifications_publisher(
    settings: UsersSettings,
    transport: httpx.BaseTransport | None = None,
    service_tokens: ServiceTokenProvider | None = None,
) -> NotificationPublisher:
    """Publicador com o token de servico do users-api, quando ha `SERVICE_CLIENT_SECRET`."""

    client = httpx.Client(
        base_url=settings.notifications_api_base_url,
        timeout=settings.notifications_api_timeout_seconds,
        transport=transport,
    )
    tokens = service_tokens or build_service_token_provider(settings)
    return NotificationPublisher(
        build_publish_request(client),
        tokens,
        timeout_seconds=settings.notifications_api_timeout_seconds,
    )
