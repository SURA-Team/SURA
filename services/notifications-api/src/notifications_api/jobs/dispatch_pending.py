"""Passagem `notifications-dispatch` (SPEC-040, T045; D4).

Cada execucao faz uma passagem e termina, com as mesmas variaveis do servico:

    python -m notifications_api.jobs.dispatch_pending

Ela pega o que o despacho imediato depois do 202 nao concluiu: o evento com Usuarios fora,
a reserva vencida de um processo que caiu e a publicacao feita durante uma parada. O
agendamento fica com quem executa: no Compose, um laco que repete a cada
`NOTIFICATIONS_DISPATCH_INTERVAL_SECONDS` (padrao 30). A saida e uma linha JSON com o
resumo da passagem, so com contagens. O codigo de saida e 1 quando Usuarios nao
respondeu: os eventos voltam para a espera, e a passagem seguinte tenta de novo.
"""

from __future__ import annotations

import json
import logging
import sys

from sura_common.logging import build_log_record
from sura_common.tracing import generate_correlation_id

from notifications_api.api.dependencies import (
    build_dispatch_policy,
    get_catalog,
    get_notifications_settings,
    get_push_sender,
    get_session_factory,
    get_user_directory,
    utc_now,
)
from notifications_api.application.dispatch_notifications import DispatchNotifications
from notifications_api.infrastructure.json_logging import json_stdout_logger
from notifications_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

LOGGER_NAME = "notifications_api.jobs.dispatch_pending"
SERVICE_NAME = "notifications-api"


def build_dispatcher(logger: logging.Logger) -> DispatchNotifications:
    settings = get_notifications_settings()
    return DispatchNotifications(
        unit_of_work=PostgresUnitOfWork(get_session_factory()),
        directory=get_user_directory(),
        sender=get_push_sender(),
        catalog=get_catalog(),
        clock=utc_now,
        policy=build_dispatch_policy(settings),
        env=settings.sura_env,
        logger=logger,
    )


def main(
    dispatcher: DispatchNotifications | None = None,
    logger: logging.Logger | None = None,
) -> int:
    settings = get_notifications_settings()
    logger = logger or json_stdout_logger(LOGGER_NAME)
    correlation_id = generate_correlation_id()
    dispatcher = dispatcher or build_dispatcher(logger)

    report = dispatcher.run_pass(correlation_id)
    record = build_log_record(
        level="WARNING" if report.users_unavailable else "INFO",
        service=SERVICE_NAME,
        env=settings.sura_env,
        message="Passagem do despacho concluida",
        eventType="notifications_dispatch_finished",
        correlationId=correlation_id,
        **report.as_log_fields(),
    )
    logger.log(
        logging.WARNING if report.users_unavailable else logging.INFO,
        json.dumps(record, ensure_ascii=False),
    )
    return 1 if report.users_unavailable else 0


if __name__ == "__main__":
    sys.exit(main())
