"""Execucao da verificacao da quarentena (ADR-023, TASK-ARQ-002).

Cada execucao faz uma passagem e termina, com as mesmas variaveis do servico:

    python -m files_api.jobs.verify_quarantine

Na passagem:

1. cada arquivo em quarentena sem varredura pedida cujo envio ja chegou ao bucket de
   quarentena e verificado (conteudo, limites, reprocessamento e pedido de varredura);
   o que ainda nao chegou fica para a proxima execucao;
2. cada arquivo com varredura pedida ha mais de 15 minutos sem resultado e removido.

PENDENTE (TASK-ARQ-002): o gatilho que avisa o servico de que o envio terminou. Nenhum
documento aprovado o define. Esta rotina e o mecanismo provisorio: procurar os envios
concluidos a cada execucao. Ela continua necessaria para o prazo de 15 minutos mesmo
depois de definido o gatilho. O agendamento fica com o ambiente que executa o servico,
com intervalo bem menor que 15 minutos.

A saida e uma linha JSON por arquivo tratado ou com falha e um resumo. O codigo de
saida e 1 quando algum arquivo falhou; ele volta na execucao seguinte.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field

from sura_common.logging import build_log_record

from files_api.api.dependencies import (
    build_file_repository,
    build_quarantine_verification,
)
from files_api.application.errors import (
    FileContentNotReceivedError,
    StoredFileNotFoundError,
)
from files_api.application.ports.file_repository import FileRepository
from files_api.application.quarantine import (
    QuarantineVerification,
    VerificationOutcome,
    VerificationReport,
)
from files_api.infrastructure.json_logging import json_stdout_logger
from files_api.settings import load_files_settings

LOGGER_NAME = "files_api.jobs.verify_quarantine"
SERVICE_NAME = "files-api"


@dataclass
class QuarantinePassReport:
    verified: list[VerificationReport] = field(default_factory=list)
    waiting_upload: int = 0
    expired: list[str] = field(default_factory=list)
    failures: list[tuple[str, str]] = field(default_factory=list)


def run_pass(
    verification: QuarantineVerification,
    repository: FileRepository,
) -> QuarantinePassReport:
    """Uma passagem: verifica os envios concluidos e aplica o prazo da varredura."""

    report = QuarantinePassReport()

    for record in repository.list_awaiting_verification():
        try:
            report.verified.append(verification.verify(record.file_id))
        except FileContentNotReceivedError:
            report.waiting_upload += 1
        except StoredFileNotFoundError:
            continue
        # Uma falha nao interrompe a passagem: o arquivo volta na proxima execucao.
        except Exception as exc:  # noqa: BLE001
            report.failures.append((record.file_id, type(exc).__name__))

    try:
        report.expired.extend(verification.expire_pending_scans())
    except Exception as exc:  # noqa: BLE001
        report.failures.append(("*", type(exc).__name__))

    return report


def main() -> int:
    settings = load_files_settings()
    repository = build_file_repository(settings)
    verification = build_quarantine_verification(settings, repository)
    report = run_pass(verification, repository)
    log_report(report, env=settings.sura_env)
    return 1 if report.failures else 0


def log_report(
    report: QuarantinePassReport,
    env: str,
    logger: logging.Logger | None = None,
) -> None:
    """Registra cada arquivo tratado, cada falha e o resumo da passagem.

    O log tecnico traz identificador, situacao e motivo, nunca o conteudo.
    """

    target = logger or json_stdout_logger(LOGGER_NAME)

    for item in report.verified:
        if item.outcome is VerificationOutcome.ALREADY_HANDLED:
            continue
        level = "INFO"
        if item.outcome in (VerificationOutcome.REJECTED, VerificationOutcome.SCANNER_UNAVAILABLE):
            level = "WARNING"
        _log(
            target,
            env,
            level,
            "Arquivo da quarentena verificado",
            "quarantine_file_verified",
            fileId=item.file_id,
            outcome=item.outcome.value,
            reason=item.reason.value if item.reason else None,
            released=item.released,
        )

    for file_id in report.expired:
        _log(
            target,
            env,
            "WARNING",
            "Arquivo removido sem resultado da varredura",
            "quarantine_scan_expired",
            fileId=file_id,
        )

    for file_id, error_type in report.failures:
        _log(
            target,
            env,
            "WARNING",
            "Falha ao verificar arquivo da quarentena",
            "quarantine_verification_failed",
            fileId=file_id,
            errorType=error_type,
        )

    _log(
        target,
        env,
        "WARNING" if report.failures else "INFO",
        "Passagem da quarentena concluida",
        "quarantine_pass_finished",
        verifiedCount=sum(
            1 for item in report.verified if item.outcome is not VerificationOutcome.ALREADY_HANDLED
        ),
        waitingUploadCount=report.waiting_upload,
        expiredCount=len(report.expired),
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
