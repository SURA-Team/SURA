"""Rotina do pedido de envio de avisos ao Servico de Notificacoes (SPEC-040, D3).

Cada execucao faz uma passagem e termina, com as mesmas variaveis do servico:

    python -m users_api.jobs.publish_notifications

Na passagem:

1. o pedido criado ha mais de 30 dias e apagado, sem publicar;
2. os pedidos vencidos sao reservados por 60 segundos, publicados em lotes de ate 100 e
   apagados quando aceitos; os que falham voltam com espera de 5 segundos a 5 minutos,
   ou de uma hora se o Servico de Notificacoes os recusou (400 ou 403).

O agendamento fica com o ambiente que executa o servico, a cada 30 segundos (laco
`users-notifications` do Compose). A saida e uma linha JSON por pedido com falha e um
resumo. O codigo de saida e 0 mesmo com falha de publicacao: o pedido volta sozinho.
"""

from __future__ import annotations

from sura_common.tracing import generate_correlation_id

from users_api.application.notification_outbox import (
    NotificationOutboxDispatcher,
    OutboxPassReport,
)
from users_api.infrastructure.clients.notifications_api_publisher import (
    build_notifications_publisher,
)
from users_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.notification_outbox_log import log_outbox_report
from users_api.infrastructure.postgres_notification_outbox import (
    PostgresNotificationOutbox,
)
from users_api.settings import UsersSettings, load_users_settings


def build_dispatcher(settings: UsersSettings) -> NotificationOutboxDispatcher:
    session_factory = create_session_factory(create_database_engine(settings.database_url))
    return NotificationOutboxDispatcher(
        outbox=PostgresNotificationOutbox(session_factory),
        publisher=build_notifications_publisher(settings),
    )


def run_pass(dispatcher: NotificationOutboxDispatcher) -> OutboxPassReport:
    return dispatcher.run_pass(correlation_id=generate_correlation_id())


def main() -> int:
    settings = load_users_settings()
    report = run_pass(build_dispatcher(settings))
    log_outbox_report(report, env=settings.sura_env)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
