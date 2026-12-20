"""Rotina `chat-message-purge` (SPEC-026, pesquisa R7; ADR-059, item 2).

Cada execucao faz uma passagem e termina, com as mesmas variaveis do servico:

    python -m chat_api.jobs.purge_expired_messages

Apaga, em lotes, as mensagens enviadas ha mais de `CHAT_MESSAGE_RETENTION_MONTHS` meses
(padrao 60), com lotes de `CHAT_MESSAGE_PURGE_BATCH_SIZE` (padrao 500). O agendamento,
uma vez por dia, fica com quem executa: no Compose, um laco que repete a cada
`CHAT_MESSAGE_PURGE_INTERVAL_SECONDS` (padrao 86400), como o `chat-member-reconciliation`.

A saida e uma linha JSON de log tecnico por execucao (ADR-008; ADR-059, item 7), com o
corte, o prazo, a quantidade apagada, os lotes e a duracao, sem identificar mensagens nem
conversas. O codigo de saida e 1 quando a configuracao e invalida (nada e apagado) ou
quando um lote falha (o que sobrou sai na execucao seguinte).

A lista de extensoes (`MessagePurgeExtension`) comeca vazia: cada spec que guarda algo
fora do banco do Chat ligado a uma mensagem, como os anexos da SPEC-029, registra a sua
em `EXTENSIONS`.

SPEC-029 (T027; pesquisa R6): os anexos do lote entram em `pending_file_unlinks` na
transacao do lote, e, depois do expurgo, a rotina desfaz os vinculos pendentes no Servico
de Arquivos, fora de transacao, com uma segunda linha de log (`chat_attachment_unlink`).
Uma falha nos desvinculos nao muda o codigo de saida: o que sobrou fica para o dia
seguinte e o arquivo sem vinculo sai em 24 horas (ADR-015).
"""

from __future__ import annotations

import json
import logging
import os
import sys
from collections.abc import Callable

from sura_common.logging import build_log_record
from sura_common.tracing import generate_correlation_id

from chat_api.api.dependencies import (
    get_attachment_files,
    get_chat_settings,
    get_session_factory,
)
from chat_api.application.attachment_purge import (
    AttachmentPurgeExtension,
    PendingUnlinks,
)
from chat_api.application.message_purge import MessagePurge
from chat_api.application.ports.message_purge import MessagePurgeExtension
from chat_api.infrastructure.json_logging import json_stdout_logger
from chat_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork
from chat_api.settings import DEFAULT_SURA_ENV, ChatSettings

LOGGER_NAME = "chat_api.jobs.purge_expired_messages"
SERVICE_NAME = "chat-api"

# Extensoes registradas na montagem da rotina (pesquisa R7). Vazia na SPEC-026; a
# SPEC-029 registra a dos anexos.
EXTENSIONS: tuple[MessagePurgeExtension, ...] = (AttachmentPurgeExtension(),)


def build_pending_unlinks() -> PendingUnlinks:
    return PendingUnlinks(
        PostgresUnitOfWork(get_session_factory()), get_attachment_files()
    )


def build_purge(settings: ChatSettings) -> MessagePurge:
    return MessagePurge(
        unit_of_work=PostgresUnitOfWork(get_session_factory()),
        retention_months=settings.message_retention_months,
        batch_size=settings.message_purge_batch_size,
        extensions=EXTENSIONS,
    )


def main(
    purge: MessagePurge | None = None,
    logger: logging.Logger | None = None,
    load_settings: Callable[[], ChatSettings] = get_chat_settings,
    unlinks: PendingUnlinks | None = None,
) -> int:
    logger = logger or json_stdout_logger(LOGGER_NAME)
    correlation_id = generate_correlation_id()

    try:
        settings = load_settings()
    except ValueError as exc:
        # Prazo ou lote invalido: a rotina nao comeca e nada e apagado (pesquisa R7).
        logger.error(
            json.dumps(
                build_log_record(
                    level="ERROR",
                    service=SERVICE_NAME,
                    env=os.environ.get("SURA_ENV", DEFAULT_SURA_ENV),
                    message="Expurgo nao iniciado: configuracao invalida",
                    eventType="chat_message_purge_failed",
                    reason=str(exc),
                    correlationId=correlation_id,
                ),
                ensure_ascii=False,
            )
        )
        return 1

    # Os desvinculos so rodam na montagem padrao ou quando quem chama os passa.
    if purge is None and unlinks is None:
        unlinks = build_pending_unlinks()
    purge = purge or build_purge(settings)
    report = purge.run()
    logger.info(
        json.dumps(
            build_log_record(
                level="WARNING" if report.failed else "INFO",
                service=SERVICE_NAME,
                env=settings.sura_env,
                message=(
                    "Expurgo das mensagens interrompido"
                    if report.failed
                    else "Expurgo das mensagens concluido"
                ),
                eventType="chat_message_purge_finished",
                cutoff=report.cutoff.isoformat() if report.cutoff is not None else None,
                retentionMonths=report.retention_months,
                deleted=report.deleted,
                batches=report.batches,
                durationMs=round(report.duration_seconds * 1000),
                failure=report.failure,
                correlationId=correlation_id,
            ),
            ensure_ascii=False,
        )
    )
    if unlinks is not None:
        unlink_report = unlinks.run(correlation_id)
        logger.info(
            json.dumps(
                build_log_record(
                    level="WARNING"
                    if unlink_report.failed or unlink_report.pending
                    else "INFO",
                    service=SERVICE_NAME,
                    env=settings.sura_env,
                    message="Desvinculo dos anexos no Servico de Arquivos",
                    eventType="chat_attachment_unlink",
                    done=unlink_report.done,
                    pending=unlink_report.pending,
                    durationMs=round(unlink_report.duration_seconds * 1000),
                    failure=unlink_report.failure,
                    correlationId=correlation_id,
                ),
                ensure_ascii=False,
            )
        )
    return 1 if report.failed else 0


if __name__ == "__main__":
    sys.exit(main())
