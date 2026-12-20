"""Rotina do pedido de envio de avisos ao Servico de Notificacoes (SPEC-037, D3).

Os casos de uso publicam o aviso logo depois de cada alteracao. Esta rotina repete o que
nao foi aceito, com as mesmas variaveis do servico:

    python -m tasks_api.jobs.publish_notifications

Na passagem:

1. o pedido criado ha mais de 30 dias e apagado, sem publicar;
2. os pedidos vencidos sao reservados por 60 segundos, publicados em lotes de ate 100 e
   apagados quando aceitos; os que falham voltam com espera de 5 segundos a 5 minutos, ou
   de uma hora se o Servico de Notificacoes os recusou (400 ou 403).

O agendamento fica com quem executa, a cada 30 segundos (laco `tasks-notifications` do
Compose). A saida e uma linha JSON por pedido com falha e um resumo. O codigo de saida e 0
mesmo com falha de publicacao: o pedido volta sozinho.
"""

from __future__ import annotations

import logging
import sys

from sura_common.tracing import generate_correlation_id

from tasks_api.api.dependencies import (
    build_notification_outbox_dispatcher,
    get_notification_publisher,
    get_session_factory,
    get_tasks_settings,
)
from tasks_api.application.notification_outbox import (
    NotificationOutboxDispatcher,
    OutboxPassReport,
)
from tasks_api.infrastructure.notice_log import log_outbox_report


def run_pass(
    dispatcher: NotificationOutboxDispatcher, correlation_id: str
) -> OutboxPassReport:
    return dispatcher.run_pass(correlation_id=correlation_id)


def main(
    dispatcher: NotificationOutboxDispatcher | None = None,
    logger: logging.Logger | None = None,
) -> int:
    settings = get_tasks_settings()
    correlation_id = generate_correlation_id()
    dispatcher = dispatcher or build_notification_outbox_dispatcher(
        get_session_factory(), get_notification_publisher()
    )
    report = run_pass(dispatcher, correlation_id)
    log_outbox_report(report, settings.sura_env, correlation_id=correlation_id, logger=logger)
    return 0


if __name__ == "__main__":
    sys.exit(main())
