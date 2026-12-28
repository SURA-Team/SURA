"""Rotina do pedido de envio dos avisos do Chat (SPEC-028, pesquisa R4; decisão D4).

O envio da mensagem publica o aviso logo depois do commit. Esta rotina repete o que não
foi aceito, com as mesmas variáveis do serviço:

    python -m chat_api.jobs.publish_notifications

Na passagem:

1. o pedido criado há mais de 30 dias é apagado, sem publicar;
2. os pedidos vencidos são reservados por 60 segundos, publicados em lotes de até 100 e
   apagados quando aceitos; os que falham voltam com espera de 5 segundos a 5 minutos,
   ou de uma hora se o Serviço de Notificações os recusou (400 ou 403).

O agendamento fica com o ambiente que executa o serviço, a cada 30 segundos (laço
`chat-notifications` do Compose, como o `files-notifications`). A saída é uma linha JSON
por pedido com falha e um resumo. O código de saída é 0 mesmo com falha de publicação: o
pedido volta sozinho.
"""

from __future__ import annotations

from sura_common.tracing import generate_correlation_id

from chat_api.api.dependencies import (
    build_notification_outbox_dispatcher,
    get_chat_settings,
    get_notification_publishing,
    get_session_factory,
)
from chat_api.application.notification_publisher import (
    NotificationOutboxDispatcher,
    OutboxPassReport,
)
from chat_api.infrastructure.notification_outbox_log import NotificationOutboxLogger


def run_pass(dispatcher: NotificationOutboxDispatcher) -> OutboxPassReport:
    return dispatcher.run_pass(correlation_id=generate_correlation_id())


def main() -> int:
    settings = get_chat_settings()
    dispatcher = build_notification_outbox_dispatcher(
        get_session_factory(), get_notification_publishing()
    )
    NotificationOutboxLogger(env=settings.sura_env).report(run_pass(dispatcher), summary=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
