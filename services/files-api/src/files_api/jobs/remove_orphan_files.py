"""Execucao da rotina diaria de remocao dos arquivos orfaos (ADR-015).

Cada execucao faz uma passagem e termina, com as mesmas variaveis do servico:

    python -m files_api.jobs.remove_orphan_files

O agendamento diario fica com o ambiente que executa o servico. O resultado sai em
JSON na saida padrao, uma linha por arquivo e um resumo, e a saida e 1 quando algum
arquivo nao pode ser removido.
"""

from __future__ import annotations

import json
import logging

from sura_common.logging import build_log_record

from files_api.api.dependencies import build_file_repository, build_object_storage
from files_api.application.orphan_cleanup import OrphanCleanupReport, OrphanFileCleanup
from files_api.infrastructure.json_logging import json_stdout_logger
from files_api.settings import load_files_settings

LOGGER_NAME = "files_api.jobs.remove_orphan_files"
SERVICE_NAME = "files-api"


def main() -> int:
    settings = load_files_settings()
    cleanup = OrphanFileCleanup(
        repository=build_file_repository(settings),
        storage=build_object_storage(settings),
    )

    report = cleanup.run()
    log_report(report, env=settings.sura_env)

    return 1 if report.failures else 0


def log_report(
    report: OrphanCleanupReport,
    env: str,
    logger: logging.Logger | None = None,
) -> None:
    """Registra cada arquivo removido, cada falha e o resumo da execucao."""

    target = logger or json_stdout_logger(LOGGER_NAME)

    for file_id in report.removed:
        _log(target, env, "INFO", "Arquivo orfao removido", "orphan_file_removed", fileId=file_id)

    for failure in report.failures:
        _log(
            target,
            env,
            "WARNING",
            "Falha ao remover arquivo orfao",
            "orphan_file_removal_failed",
            fileId=failure.file_id,
            errorType=failure.error_type,
        )

    _log(
        target,
        env,
        "WARNING" if report.failures else "INFO",
        "Rotina de orfaos concluida",
        "orphan_cleanup_finished",
        removedCount=len(report.removed),
        failedCount=len(report.failures),
    )


def _log(
    logger: logging.Logger,
    env: str,
    level: str,
    message: str,
    event_type: str,
    **context: object,
) -> None:
    record = build_log_record(
        level=level,
        service=SERVICE_NAME,
        env=env,
        message=message,
        eventType=event_type,
        **context,
    )
    logger.log(logging.getLevelName(level), json.dumps(record, ensure_ascii=False))


if __name__ == "__main__":
    raise SystemExit(main())
