"""Publicacao do aviso logo depois da mudanca confirmada (SPEC-040, D3 e SC-002).

Chamada pela verificacao da quarentena depois de cada `transition`. Nunca levanta: a
falha so vai para o log, e o pedido de envio fica para a rotina
`files_api.jobs.publish_notifications`.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Sequence

from sura_common.logging import build_log_record

from files_api.application.notification_outbox import NotificationOutboxDispatcher
from files_api.infrastructure.json_logging import json_stdout_logger
from files_api.infrastructure.notification_outbox_log import (
    LOGGER_NAME,
    SERVICE_NAME,
    log_outbox_report,
)


class ImmediateNotificationPublisher:
    """Publica na hora os pedidos de envio gravados pela mudanca."""

    def __init__(
        self,
        dispatcher: NotificationOutboxDispatcher,
        env: str,
        logger: logging.Logger | None = None,
    ) -> None:
        self._dispatcher = dispatcher
        self._env = env
        self._logger = logger or json_stdout_logger(LOGGER_NAME)

    def publish_now(self, event_keys: Sequence[str]) -> None:
        if not event_keys:
            return
        try:
            report = self._dispatcher.publish_now(event_keys)
        except Exception as exc:  # noqa: BLE001
            # O banco ou o cliente falhou: o pedido continua gravado para a rotina.
            record = build_log_record(
                level="WARNING",
                service=SERVICE_NAME,
                env=self._env,
                message="Falha na publicacao imediata do aviso; fica para a rotina",
                eventType="notification_outbox_immediate_failed",
                dependency="notifications-api",
                errorType=type(exc).__name__,
            )
            self._logger.warning(json.dumps(record, ensure_ascii=False))
            return
        log_outbox_report(report, env=self._env, logger=self._logger, summary=False)
