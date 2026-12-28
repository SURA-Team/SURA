"""Rotina que grava o fim da emergencia e o vencimento da concessao individual (SPEC-002, R5).

A validade ja e conferida em cada consulta (T11): esta rotina nao muda acesso nenhum,
so grava na auditoria "Acesso excepcional a arquivos", uma vez, o que venceu desde a
ultima passagem. Roda no laco da `files-quarantine`, depois da `verify_quarantine`:

    python -m files_api.jobs.record_access_expirations

A saida e uma linha JSON de resumo, sem nome de pessoa nem motivo. O codigo de saida e
1 quando a passagem falha; o que ficou sem registro volta na execucao seguinte.
"""

from __future__ import annotations

import json
import logging

from sura_common.logging import build_log_record

from files_api.api.dependencies import get_access_audit_log, get_folder_repository
from files_api.application.access_expiration_audit import (
    AccessExpirationAudit,
    ExpirationReport,
)
from files_api.infrastructure.json_logging import json_stdout_logger
from files_api.settings import load_files_settings

LOGGER_NAME = "files_api.jobs.record_access_expirations"
SERVICE_NAME = "files-api"


def main() -> int:
    settings = load_files_settings()
    logger = json_stdout_logger(LOGGER_NAME)
    try:
        report = AccessExpirationAudit(get_folder_repository(), get_access_audit_log()).run()
    except Exception as exc:  # noqa: BLE001
        _log(logger, settings.sura_env, "WARNING", "Falha ao registrar vencimentos de acesso",
             "access_expirations_failed", errorType=type(exc).__name__)
        return 1
    log_report(report, env=settings.sura_env, logger=logger)
    return 0


def log_report(report: ExpirationReport, env: str, logger: logging.Logger | None = None) -> None:
    _log(
        logger or json_stdout_logger(LOGGER_NAME),
        env,
        "INFO",
        "Vencimentos de acesso registrados",
        "access_expirations_recorded",
        expiredGrantCount=report.expired_grants,
        endedEmergencyCount=report.ended_emergencies,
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
