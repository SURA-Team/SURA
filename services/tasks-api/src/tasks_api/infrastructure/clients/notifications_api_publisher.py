"""Cliente de `publishNotifications`, do Servico de Notificacoes (SPEC-037, D3).

O `NotificationPublisher` do sura-common monta o corpo, pede o token de servico de
`gerenciamento-de-tarefas` para `notificacoes` (ADR-031), envia em lotes de ate 100 e
interpreta a resposta. Aqui fica so a chamada HTTP, com o tempo limite configurado. Sem
retentativa nem circuit breaker: quem repete e a rotina do pedido de envio.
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

from tasks_api.settings import TasksSettings


def build_publish_request(client: httpx.Client) -> SendPublishRequest:
    """`POST` no caminho relativo a `NOTIFICATIONS_API_BASE_URL`."""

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
    settings: TasksSettings,
    service_tokens: ServiceTokenProvider | None,
    transport: httpx.BaseTransport | None = None,
) -> NotificationPublisher:
    """Publicador com o token de servico do tasks-api, quando ha `SERVICE_CLIENT_SECRET`."""

    dependency = settings.notifications_api
    # A URL-base termina em `/api/v1`; a barra final faz o caminho relativo ficar embaixo.
    base_url = dependency.base_url.rstrip("/") + "/"
    client = httpx.Client(
        base_url=base_url, timeout=dependency.timeout_seconds, transport=transport
    )
    return NotificationPublisher(
        build_publish_request(client),
        service_tokens,
        timeout_seconds=dependency.timeout_seconds,
    )
