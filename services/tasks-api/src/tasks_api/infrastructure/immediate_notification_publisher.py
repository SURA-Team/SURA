"""Publicacao do aviso logo depois da alteracao confirmada (SPEC-037, D3 e SC-002).

Chamada pelos casos de uso depois do commit. Nunca levanta: a falha so vai para o log, e o
pedido de envio fica para a rotina `tasks_api.jobs.publish_notifications`. A acao do
usuario nunca depende do Servico de Notificacoes.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence

from tasks_api.application.notification_outbox import NotificationOutboxDispatcher
from tasks_api.infrastructure.notice_log import log_immediate_failure, log_outbox_report


class ImmediateNotificationPublisher:
    """Publica na hora os pedidos de envio gravados pela alteracao."""

    def __init__(
        self,
        dispatcher: NotificationOutboxDispatcher,
        env: str,
        logger: logging.Logger | None = None,
    ) -> None:
        self._dispatcher = dispatcher
        self._env = env
        self._logger = logger

    def publish_now(self, event_keys: Sequence[str], correlation_id: str | None) -> None:
        if not event_keys:
            return
        try:
            report = self._dispatcher.publish_now(event_keys, correlation_id)
        except Exception as exc:  # noqa: BLE001
            # O banco ou o cliente falhou: o pedido continua gravado para a rotina.
            log_immediate_failure(self._env, correlation_id, type(exc).__name__, self._logger)
            return
        log_outbox_report(
            report,
            self._env,
            correlation_id=correlation_id,
            logger=self._logger,
            summary=False,
        )
