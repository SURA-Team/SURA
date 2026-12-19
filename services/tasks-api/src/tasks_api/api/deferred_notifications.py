"""Publicacao do aviso depois da resposta HTTP (SPEC-037, D3 e SC-002).

Com o Servico de Notificacoes lento, publicar dentro da requisicao faria quem conclui ou
edita a tarefa esperar o tempo limite da chamada. Como no chat-api, a publicacao vai para
`BackgroundTasks`. Se o processo cair antes dela, a rotina `publish_notifications` entrega o
pedido, que ja esta gravado.
"""

from __future__ import annotations

from collections.abc import Sequence

from fastapi import BackgroundTasks

from tasks_api.application.ports.notification_outbox import (
    ImmediateNotificationPublishing,
)


class DeferredNotificationPublisher:
    """Agenda a publicacao para logo depois da resposta."""

    def __init__(
        self, background_tasks: BackgroundTasks, publisher: ImmediateNotificationPublishing
    ) -> None:
        self._background_tasks = background_tasks
        self._publisher = publisher

    def publish_now(self, event_keys: Sequence[str], correlation_id: str | None) -> None:
        if event_keys:
            self._background_tasks.add_task(
                self._publisher.publish_now, list(event_keys), correlation_id
            )
