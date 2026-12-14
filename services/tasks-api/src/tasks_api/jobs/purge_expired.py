"""Rotina da guarda de 5 anos (SPEC-035, T080; D14, DEC-024 q1, ADR-046).

Cada execucao faz uma passagem e termina:

    python -m tasks_api.jobs.purge_expired

Conecta com `TASKS_PURGE_DATABASE_URL`, o papel `sura_tarefas_expurgo`, o unico que pode
apagar (D12). Apaga as tarefas com `coalesce(deleted_at, completed_at)` anterior a
`TASKS_RETENTION_YEARS` anos (padrao 5): a guarda da excluida conta da exclusao, mesmo que
ela tenha sido concluida antes (SPEC-036, D24). Em lotes de 500: em cada lote, numa transacao,
primeiro o historico, depois as tarefas, e um evento `TasksPurged` so com a quantidade.
A tarefa aberta nunca entra: so a concluida ou a excluida, conferida de novo ao apagar,
porque a concluida pode ser reaberta no meio do lote (SPEC-036, D7). O agendamento diario fica com
o ambiente que executa o servico (ADR-044); no ambiente local, a rotina roda a mao. A
saida e uma linha JSON com o resumo.
"""

from __future__ import annotations

import json
import logging
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from sura_common.logging import build_log_record
from sura_common.tracing import generate_correlation_id

from tasks_api.api.dependencies import get_audit_trail, get_tasks_settings
from tasks_api.application.ports.audit_trail import AuditTrail
from tasks_api.domain.audit import AuditAction, AuditEvent
from tasks_api.domain.task import TaskStatus
from tasks_api.infrastructure.database.models import TaskHistoryModel, TaskModel
from tasks_api.infrastructure.database.session import (
    create_database_engine,
    create_session_factory,
)
from tasks_api.infrastructure.json_logging import json_stdout_logger

LOGGER_NAME = "tasks_api.jobs.purge_expired"
SERVICE_NAME = "tasks-api"
BATCH_SIZE = 500
# Tentativas de cada lote quando uma tarefa dele muda antes de ser apagada.
MAX_BATCH_ATTEMPTS = 5
PURGE_RESOURCE = "task"


@dataclass(frozen=True, slots=True)
class PurgeReport:
    cutoff: datetime
    purged: int
    batches: int


class PurgeConflictError(RuntimeError):
    """As tarefas do lote mudaram em todas as tentativas; nada do lote foi apagado."""


class _BatchChangedError(Exception):
    """Uma tarefa do lote mudou depois da selecao: a transacao precisa ser desfeita."""


def retention_cutoff(now: datetime, years: int) -> datetime:
    """`now` menos `years` anos; o 29 de fevereiro vira 28 no ano sem ele."""

    try:
        return now.replace(year=now.year - years)
    except ValueError:
        return now.replace(year=now.year - years, day=28)


class ExpiredTaskPurge:
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        audit_trail: AuditTrail,
        *,
        retention_years: int,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
        batch_size: int = BATCH_SIZE,
    ) -> None:
        self._session_factory = session_factory
        self._audit_trail = audit_trail
        self._retention_years = retention_years
        self._now = now
        self._batch_size = batch_size

    def run(self, correlation_id: str | None) -> PurgeReport:
        cutoff = retention_cutoff(self._now(), self._retention_years)
        purged = batches = 0
        while True:
            count = self._purge_batch(cutoff)
            if count == 0:
                break
            purged += count
            batches += 1
            self._audit_trail.record(
                AuditEvent(
                    event_id=str(uuid4()),
                    action=AuditAction.TASKS_PURGED,
                    resource_type=PURGE_RESOURCE,
                    resource_id=f"lote-{batches}",
                    user_id=None,
                    correlation_id=correlation_id,
                    metadata={"count": count},
                )
            )
            if count < self._batch_size:
                break
        return PurgeReport(cutoff=cutoff, purged=purged, batches=batches)

    def _purge_batch(self, cutoff: datetime) -> int:
        """Um lote, com nova selecao quando uma tarefa dele muda antes de ser apagada."""

        cause: Exception | None = None
        for _ in range(MAX_BATCH_ATTEMPTS):
            try:
                return self._try_batch(cutoff)
            except (_BatchChangedError, IntegrityError) as error:
                # `IntegrityError`: a tarefa ganhou historico novo entre os dois DELETE.
                cause = error
        raise PurgeConflictError(
            f"O lote do expurgo mudou em {MAX_BATCH_ATTEMPTS} tentativas seguidas."
        ) from cause

    def _try_batch(self, cutoff: datetime) -> int:
        """Um lote numa transacao: o historico primeiro, depois as tarefas."""

        # A mesma expressao de `ix_tasks_retention`.
        retained_since = func.coalesce(TaskModel.deleted_at, TaskModel.completed_at)
        is_expired = and_(
            # A aberta nunca entra, mesmo com uma data preenchida.
            or_(TaskModel.status == TaskStatus.DONE.value, TaskModel.deleted_at.is_not(None)),
            retained_since < cutoff,
        )
        with self._session_factory.begin() as session:
            # Sem `FOR UPDATE`: o papel do expurgo nao tem UPDATE (D12). Ate o DELETE, a
            # concluida pode ser reaberta; por isso, ele repete a condicao da guarda.
            ids = list(
                session.execute(
                    select(TaskModel.id)
                    .where(is_expired)
                    .order_by(retained_since)
                    .limit(self._batch_size)
                ).scalars()
            )
            if not ids:
                return 0
            session.execute(delete(TaskHistoryModel).where(TaskHistoryModel.task_id.in_(ids)))
            deleted = session.execute(
                delete(TaskModel)
                .where(TaskModel.id.in_(ids), is_expired)
                .execution_options(synchronize_session=False)
            ).rowcount
            if deleted != len(ids):
                # Desfaz tambem o historico apagado da tarefa que continua.
                raise _BatchChangedError
        return len(ids)


def main(purge: ExpiredTaskPurge | None = None, logger: logging.Logger | None = None) -> int:
    settings = get_tasks_settings()
    logger = logger or json_stdout_logger(LOGGER_NAME)
    correlation_id = generate_correlation_id()
    if purge is None:
        if not settings.purge_database_url:
            raise RuntimeError("TASKS_PURGE_DATABASE_URL deve ser informado para o expurgo.")
        purge = ExpiredTaskPurge(
            create_session_factory(create_database_engine(settings.purge_database_url)),
            get_audit_trail(),
            retention_years=settings.retention_years,
        )

    report = purge.run(correlation_id)
    record = build_log_record(
        level="INFO",
        service=SERVICE_NAME,
        env=settings.sura_env,
        message="Expurgo das tarefas concluido",
        eventType="tasks_purge_finished",
        purged=report.purged,
        batches=report.batches,
        cutoff=report.cutoff.isoformat(),
        correlationId=correlation_id,
    )
    logger.info(json.dumps(record, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
