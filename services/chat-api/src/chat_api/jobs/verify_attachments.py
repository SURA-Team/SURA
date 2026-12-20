"""Rotina `chat-attachments` (SPEC-029, T026; pesquisa R4).

Cada execucao faz uma passagem e termina, com as mesmas variaveis do servico:

    python -m chat_api.jobs.verify_attachments

Le os anexos `verifying` em lotes de `CHAT_ATTACHMENT_VERIFY_BATCH_SIZE` (padrao 50), com
`FOR UPDATE SKIP LOCKED`, e pergunta ao Servico de Arquivos (`issueFileReadUrl`): 200 vira
`available`, 404 vira `rejected`, 409 continua em verificacao, e o que passou de
`CHAT_ATTACHMENT_VERIFY_TIMEOUT_SECONDS` (padrao 1800, 30 minutos) sem resposta vira
`rejected` com alerta no log. Cada mensagem que mudou e redistribuida por
`message.updated`. O agendamento fica com quem executa: no Compose, um laco que repete a
cada `CHAT_ATTACHMENT_VERIFY_INTERVAL_SECONDS` (padrao 5), como o `chat-message-purge`.

A saida e uma linha JSON de log tecnico por execucao, com as quantidades e a duracao, sem
identificar mensagens, anexos nem arquivos. O codigo de saida e 1 quando a configuracao e
invalida ou a passagem falha (o que sobrou fica para a seguinte).
"""

from __future__ import annotations

import json
import logging
import os
import sys
from collections.abc import Callable
from datetime import timedelta

from sura_common.logging import build_log_record
from sura_common.tracing import generate_correlation_id

from chat_api.api.dependencies import (
    get_attachment_files,
    get_attachment_log,
    get_chat_settings,
    get_session_factory,
)
from chat_api.application.attachment_service import AttachmentVerifier
from chat_api.infrastructure.json_logging import json_stdout_logger
from chat_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork
from chat_api.settings import DEFAULT_SURA_ENV, ChatSettings

LOGGER_NAME = "chat_api.jobs.verify_attachments"
SERVICE_NAME = "chat-api"


def build_verifier(settings: ChatSettings) -> AttachmentVerifier:
    return AttachmentVerifier(
        PostgresUnitOfWork(get_session_factory()),
        get_attachment_files(),
        get_attachment_log(),
        batch_size=settings.attachment_verify_batch_size,
        timeout=timedelta(seconds=settings.attachment_verify_timeout_seconds),
    )


def main(
    verifier: AttachmentVerifier | None = None,
    logger: logging.Logger | None = None,
    load_settings: Callable[[], ChatSettings] = get_chat_settings,
) -> int:
    logger = logger or json_stdout_logger(LOGGER_NAME)
    correlation_id = generate_correlation_id()

    try:
        settings = load_settings()
    except ValueError as exc:
        logger.error(
            json.dumps(
                build_log_record(
                    level="ERROR",
                    service=SERVICE_NAME,
                    env=os.environ.get("SURA_ENV", DEFAULT_SURA_ENV),
                    message="Verificacao dos anexos nao iniciada: configuracao invalida",
                    eventType="chat_attachment_verify_failed",
                    reason=str(exc),
                    correlationId=correlation_id,
                ),
                ensure_ascii=False,
            )
        )
        return 1

    verifier = verifier or build_verifier(settings)
    report = verifier.run(correlation_id)
    logger.info(
        json.dumps(
            build_log_record(
                level="WARNING" if report.failed or report.unavailable else "INFO",
                service=SERVICE_NAME,
                env=settings.sura_env,
                message=(
                    "Verificacao dos anexos interrompida"
                    if report.failed
                    else "Verificacao dos anexos concluida"
                ),
                eventType="chat_attachment_verify_finished",
                checked=report.checked,
                available=report.available,
                rejected=report.rejected,
                unavailable=report.unavailable,
                durationMs=round(report.duration_seconds * 1000),
                failure=report.failure,
                correlationId=correlation_id,
            ),
            ensure_ascii=False,
        )
    )
    return 1 if report.failed else 0


if __name__ == "__main__":
    sys.exit(main())
