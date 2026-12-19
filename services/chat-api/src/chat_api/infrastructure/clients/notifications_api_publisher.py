"""Cliente de `publishNotifications`, do Serviço de Notificações (SPEC-028, pesquisa R4).

O `NotificationPublisher` do sura-common monta o corpo, pede o token de serviço de `chat`
para `notificacoes` (ADR-031), envia em lotes de até 100 e interpreta a resposta. Aqui
fica só a chamada HTTP, com o tempo limite de 3 segundos. Sem retentativa nem circuit
breaker: quem repete é a rotina do pedido de envio. É o cliente do `files-api` (SPEC-040).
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

from chat_api.infrastructure.clients.service_token import build_service_token_provider
from chat_api.settings import ChatSettings


def build_publish_request(client: httpx.Client) -> SendPublishRequest:
    """`POST` no caminho relativo a `CHAT_NOTIFICATIONS_API_URL`."""

    def send(
        path: str,
        body: Mapping[str, Any],
        headers: Mapping[str, str],
        timeout: float,
    ) -> PublishHttpResponse:
        try:
            response = client.post(path, json=dict(body), headers=dict(headers), timeout=timeout)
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
    settings: ChatSettings,
    transport: httpx.BaseTransport | None = None,
    service_tokens: ServiceTokenProvider | None = None,
) -> NotificationPublisher:
    """Publicador com o token de serviço do Chat, quando há `SERVICE_CLIENT_SECRET`."""

    # A URL-base termina em `/api/v1`; a barra final faz o caminho relativo somar a ela.
    base_url = settings.notifications_api_url.rstrip("/") + "/"
    client = httpx.Client(
        base_url=base_url,
        timeout=settings.notifications_api_timeout_seconds,
        transport=transport,
    )
    return NotificationPublisher(
        build_publish_request(client),
        service_tokens or build_service_token_provider(settings),
        timeout_seconds=settings.notifications_api_timeout_seconds,
    )
