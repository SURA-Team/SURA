"""Rotina dos avisos de prazo (SPEC-037, historia 1; D4).

Cada execucao faz uma passagem e termina, com as mesmas variaveis do servico:

    python -m tasks_api.jobs.publish_deadline_notices

A passagem le o estado vigente das tarefas abertas com prazo, grava os avisos de vespera,
do dia e de atraso que ja chegaram, no fuso `TASKS_TIME_ZONE`, e os publica no Servico de
Notificacoes; o que falhar, a rotina `publish_notifications` repete. O agendamento fica com
quem executa, a cada 60 segundos (laco `tasks-deadline-notices` do Compose), o que deixa o
aviso no celular em ate 5 minutos depois do horario (SC-001).

A saida e uma linha JSON com as contagens por tipo, a duracao e a correlacao, sem titulo,
descricao nem nome (D17). O codigo de saida e 0: a falha de publicacao fica no pedido de
envio, e a passagem seguinte continua de onde a etapa gravada parou.
"""

from __future__ import annotations

import logging
import sys
import time

from sura_common.tracing import generate_correlation_id

from tasks_api.api.dependencies import (
    build_immediate_notifications,
    get_notification_publisher,
    get_session_factory,
    get_tasks_settings,
)
from tasks_api.application.publish_deadline_notices import PublishDeadlineNotices
from tasks_api.infrastructure.notice_log import log_deadline_pass
from tasks_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork


def build_deadline_notices() -> PublishDeadlineNotices:
    settings = get_tasks_settings()
    session_factory = get_session_factory()
    return PublishDeadlineNotices(
        PostgresUnitOfWork(session_factory),
        time_zone=settings.time_zone,
        notifications=build_immediate_notifications(
            session_factory, get_notification_publisher(), settings.sura_env
        ),
    )


def main(
    deadline_notices: PublishDeadlineNotices | None = None,
    logger: logging.Logger | None = None,
) -> int:
    settings = get_tasks_settings()
    correlation_id = generate_correlation_id()
    deadline_notices = deadline_notices or build_deadline_notices()
    started = time.monotonic()
    report = deadline_notices.run_pass(correlation_id)
    log_deadline_pass(
        env=settings.sura_env,
        correlation_id=correlation_id,
        checked=report.checked,
        sent_by_type=report.sent_by_type,
        skipped_late_by_type=report.skipped_late_by_type,
        duration_ms=int((time.monotonic() - started) * 1000),
        logger=logger,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
