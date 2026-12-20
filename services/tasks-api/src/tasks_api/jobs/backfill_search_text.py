"""Rotina de preenchimento do texto buscavel (SPEC-039, T006; D2).

Roda uma vez depois da migracao `20261218_tar004a`, com as mesmas variaveis do servico:

    python -m tasks_api.jobs.backfill_search_text

Ate terminar, as tarefas antigas nao aparecem na busca por texto (os filtros ja as
encontram). Pode rodar de novo sem efeito. A saida e uma linha JSON com o resumo, sem
titulo nem descricao.
"""

from __future__ import annotations

import json
import logging
import sys

from sura_common.logging import build_log_record
from sura_common.tracing import generate_correlation_id

from tasks_api.api.dependencies import get_session_factory, get_tasks_settings
from tasks_api.application.backfill_search_text import BackfillSearchText
from tasks_api.infrastructure.json_logging import json_stdout_logger
from tasks_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

LOGGER_NAME = "tasks_api.jobs.backfill_search_text"
SERVICE_NAME = "tasks-api"


def main(
    backfill: BackfillSearchText | None = None,
    logger: logging.Logger | None = None,
) -> int:
    settings = get_tasks_settings()
    logger = logger or json_stdout_logger(LOGGER_NAME)
    backfill = backfill or BackfillSearchText(PostgresUnitOfWork(get_session_factory()))

    report = backfill.run()
    record = build_log_record(
        level="INFO",
        service=SERVICE_NAME,
        env=settings.sura_env,
        message="Preenchimento do texto buscavel concluido",
        eventType="tasks_search_text_backfill_finished",
        filled=report.filled,
        batches=report.batches,
        correlationId=generate_correlation_id(),
    )
    logger.info(json.dumps(record, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
