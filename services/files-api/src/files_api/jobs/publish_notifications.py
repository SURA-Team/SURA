"""Rotina do pedido de envio de avisos ao Servico de Notificacoes (SPEC-040, D3).

A verificacao da quarentena publica o aviso logo depois de cada mudanca. Esta rotina
repete o que nao foi aceito, com as mesmas variaveis do servico:

    python -m files_api.jobs.publish_notifications

Na passagem:

1. o pedido criado ha mais de 30 dias e apagado, sem publicar;
2. os pedidos vencidos sao reservados por 60 segundos, publicados em lotes de ate 100 e
   apagados quando aceitos; os que falham voltam com espera de 5 segundos a 5 minutos,
   ou de uma hora se o Servico de Notificacoes os recusou (400 ou 403).

So faz sentido com `FILES_REPOSITORY_BACKEND` `postgres`; com `memory`, termina sem
fazer nada. O agendamento fica com o ambiente que executa o servico, a cada 30 segundos
(laco `files-notifications` do Compose). A saida e uma linha JSON por pedido com falha e
um resumo. O codigo de saida e 0 mesmo com falha de publicacao: o pedido volta sozinho.
"""

from __future__ import annotations

from sura_common.tracing import generate_correlation_id

from files_api.api.dependencies import build_notification_outbox_dispatcher
from files_api.application.notification_outbox import (
    NotificationOutboxDispatcher,
    OutboxPassReport,
)
from files_api.infrastructure.notification_outbox_log import log_outbox_report
from files_api.settings import load_files_settings


def run_pass(dispatcher: NotificationOutboxDispatcher) -> OutboxPassReport:
    return dispatcher.run_pass(correlation_id=generate_correlation_id())


def main() -> int:
    settings = load_files_settings()
    if settings.repository_backend != "postgres":
        return 0
    report = run_pass(build_notification_outbox_dispatcher(settings))
    log_outbox_report(report, env=settings.sura_env)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
