"""Rotina diaria `notifications-purge` (SPEC-040, T109; D15 e FR-019).

Cada execucao faz uma passagem e termina, com as mesmas variaveis do servico:

    python -m notifications_api.jobs.purge_expired

Apaga os avisos e os eventos com mais de `NOTIFICATIONS_RETENTION_DAYS` dias (padrao 30)
e os registros de aparelho vencidos. O agendamento, uma vez por dia, fica com quem
executa: no Compose, um laco que repete a cada `NOTIFICATIONS_PURGE_INTERVAL_SECONDS`
(padrao 86400), como o `chat-message-purge`.

A saida e uma linha JSON com o resumo da passagem, so com o corte e as contagens. O codigo
de saida e 1 quando a configuracao e invalida (nada e apagado) ou quando a passagem falha
(o que sobrou sai na execucao seguinte).
"""

from __future__ import annotations

import json
import logging
import os
import sys
from collections.abc import Callable

from sura_common.logging import build_log_record
from sura_common.tracing import generate_correlation_id

from notifications_api.api.dependencies import (
    get_notifications_settings,
    get_session_factory,
    utc_now,
)
from notifications_api.application.purge_expired import PurgeExpired
from notifications_api.infrastructure.json_logging import json_stdout_logger
from notifications_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork
from notifications_api.settings import DEFAULT_SURA_ENV, NotificationsSettings

LOGGER_NAME = "notifications_api.jobs.purge_expired"
SERVICE_NAME = "notifications-api"


def build_purge(settings: NotificationsSettings) -> PurgeExpired:
    return PurgeExpired(
        unit_of_work=PostgresUnitOfWork(get_session_factory()),
        clock=utc_now,
        retention_days=settings.retention_days,
    )


def _log(logger: logging.Logger, level: int, env: str, message: str, **fields: object) -> None:
    record = build_log_record(
        level=logging.getLevelName(level),
        service=SERVICE_NAME,
        env=env,
        message=message,
        **fields,
    )
    logger.log(level, json.dumps(record, ensure_ascii=False))


def main(
    purge: PurgeExpired | None = None,
    logger: logging.Logger | None = None,
    load_settings: Callable[[], NotificationsSettings] = get_notifications_settings,
) -> int:
    logger = logger or json_stdout_logger(LOGGER_NAME)
    correlation_id = generate_correlation_id()

    try:
        settings = load_settings()
    except ValueError as exc:
        # Prazo invalido: a rotina nao comeca e nada e apagado.
        _log(
            logger,
            logging.ERROR,
            os.environ.get("SURA_ENV", DEFAULT_SURA_ENV),
            "Guarda nao iniciada: configuracao invalida",
            eventType="notifications_purge_failed",
            reason=str(exc),
            correlationId=correlation_id,
        )
        return 1

    try:
        purge = purge or build_purge(settings)
        report = purge.run()
    except Exception as exc:  # noqa: BLE001 - a falha vira log e codigo 1; o laco repete
        _log(
            logger,
            logging.ERROR,
            settings.sura_env,
            "Guarda interrompida",
            eventType="notifications_purge_failed",
            reason=type(exc).__name__,
            correlationId=correlation_id,
        )
        return 1

    _log(
        logger,
        logging.INFO,
        settings.sura_env,
        "Guarda concluida",
        eventType="notifications_purge_finished",
        correlationId=correlation_id,
        **report.as_log_fields(),
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
