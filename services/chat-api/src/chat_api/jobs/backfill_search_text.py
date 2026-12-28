"""Rotina `chat-search-backfill` (SPEC-033, T010; pesquisa R2; plano, N2).

Preenche `messages.search_text` das mensagens gravadas antes da migracao `chat033`, uma
vez, depois do deploy, com as mesmas variaveis do servico:

    python -m chat_api.jobs.backfill_search_text

Em lotes de `CHAT_SEARCH_BACKFILL_BATCH_SIZE` (padrao 500), cada um na sua transacao: le as
mensagens com texto, sem `search_text` e nao excluidas, com `FOR UPDATE SKIP LOCKED`, e
grava o `search_document` do `body` atual (a mesma funcao do envio e da edicao; a regra de
normalizacao mora so no codigo). E idempotente: rodar de novo nao muda nada, e duas
execucoes ao mesmo tempo nao pegam a mesma linha. Ate terminar, a mensagem sem
`search_text` nao e achada pela busca. A mensagem excluida fica de fora: o texto dela
nunca entra na coluna (ADR-059, item 6).

Sem agendador na nuvem ainda: roda a mao na implantacao (pendencia do Tech Lead no
plano); no Compose local, o servico `chat-search-backfill` roda uma vez e termina.

A saida e uma linha JSON de log tecnico, com a quantidade preenchida, os lotes e a
duracao, sem texto nem identificador de mensagem ou conversa. O codigo de saida e 1 quando
a configuracao e invalida (nada e gravado) ou quando um lote falha (o que sobrou sai na
execucao seguinte).
"""

from __future__ import annotations

import json
import logging
import os
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker
from sura_common.logging import build_log_record
from sura_common.tracing import generate_correlation_id

from chat_api.api.dependencies import get_session_factory
from chat_api.domain.message_search import search_document
from chat_api.infrastructure.database.models import MessageModel
from chat_api.infrastructure.json_logging import json_stdout_logger
from chat_api.settings import DEFAULT_SURA_ENV

LOGGER_NAME = "chat_api.jobs.backfill_search_text"
SERVICE_NAME = "chat-api"
BATCH_SIZE_ENV = "CHAT_SEARCH_BACKFILL_BATCH_SIZE"
DEFAULT_BATCH_SIZE = 500
MAX_BATCH_SIZE = 10_000


@dataclass(frozen=True, slots=True)
class BackfillReport:
    updated: int
    batches: int
    duration_seconds: float
    failure: str | None = None

    @property
    def failed(self) -> bool:
        return self.failure is not None


def batch_size_from_env(environ: dict[str, str] | None = None) -> int:
    """O tamanho do lote; fora de 1 a 10.000, ou nao numerico, `ValueError`."""

    raw = (environ if environ is not None else os.environ).get(BATCH_SIZE_ENV)
    if raw is None or raw == "":
        return DEFAULT_BATCH_SIZE
    value = int(raw)
    if not 1 <= value <= MAX_BATCH_SIZE:
        raise ValueError(f"{BATCH_SIZE_ENV} deve ficar entre 1 e {MAX_BATCH_SIZE}.")
    return value


def backfill_batch(session: Session, batch_size: int) -> int:
    """Um lote, na transacao de quem chama; devolve quantas mensagens preencheu."""

    rows = session.execute(
        select(MessageModel.id, MessageModel.body)
        .where(
            MessageModel.search_text.is_(None),
            MessageModel.body.is_not(None),
            MessageModel.deleted_at.is_(None),
        )
        .order_by(MessageModel.id)
        .limit(batch_size)
        .with_for_update(skip_locked=True)
    ).all()
    for message_id, body in rows:
        session.execute(
            update(MessageModel)
            .where(MessageModel.id == message_id)
            .values(search_text=search_document(body))
            .execution_options(synchronize_session=False)
        )
    return len(rows)


def run_backfill(
    session_factory: sessionmaker[Session],
    batch_size: int,
    clock: Callable[[], float] = time.perf_counter,
) -> BackfillReport:
    """Lotes ate nao sobrar mensagem a preencher, ou ate o primeiro lote com falha."""

    started = clock()
    updated = 0
    batches = 0
    while True:
        try:
            with session_factory.begin() as session:
                count = backfill_batch(session, batch_size)
        except Exception as exc:  # noqa: BLE001 - a falha vai ao log, sem o texto
            return BackfillReport(
                updated=updated,
                batches=batches,
                duration_seconds=clock() - started,
                failure=type(exc).__name__,
            )
        if count == 0:
            return BackfillReport(
                updated=updated, batches=batches, duration_seconds=clock() - started
            )
        updated += count
        batches += 1


def main(
    session_factory: sessionmaker[Session] | None = None,
    logger: logging.Logger | None = None,
    environ: dict[str, str] | None = None,
) -> int:
    logger = logger or json_stdout_logger(LOGGER_NAME)
    correlation_id = generate_correlation_id()
    env = (environ if environ is not None else os.environ).get("SURA_ENV", DEFAULT_SURA_ENV)

    try:
        batch_size = batch_size_from_env(environ)
    except ValueError as exc:
        logger.error(
            json.dumps(
                build_log_record(
                    level="ERROR",
                    service=SERVICE_NAME,
                    env=env,
                    message="Preenchimento do texto buscavel nao iniciado: configuracao invalida",
                    eventType="chat_search_backfill_failed",
                    reason=str(exc),
                    correlationId=correlation_id,
                ),
                ensure_ascii=False,
            )
        )
        return 1

    report = run_backfill(session_factory or get_session_factory(), batch_size)
    logger.info(
        json.dumps(
            build_log_record(
                level="WARNING" if report.failed else "INFO",
                service=SERVICE_NAME,
                env=env,
                message=(
                    "Preenchimento do texto buscavel interrompido"
                    if report.failed
                    else "Preenchimento do texto buscavel concluido"
                ),
                eventType="chat_search_backfill_finished",
                updated=report.updated,
                batches=report.batches,
                batchSize=batch_size,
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
