"""Rotina `tasks-assignee-reconciliation` (SPEC-035, T078; D10).

Cada execucao faz uma passagem e termina, com as mesmas variaveis do servico:

    python -m tasks_api.jobs.reconcile_assignees

O agendamento fica com quem executa: no Compose, um laco que repete a cada
`TASKS_RECONCILIATION_INTERVAL_SECONDS` (padrao 900), como o `chat-member-reconciliation`.
A saida e uma linha JSON com o resumo da passagem; cada tarefa sem dono ativo sai numa
linha de aviso `task_without_active_owner` (DEC-035). O codigo de saida e 1 quando
Usuarios ou Estrutura Organizacional nao responderam: nada muda, e a passagem seguinte
tenta de novo.
"""

from __future__ import annotations

import json
import logging
import sys

from sura_common.logging import build_log_record
from sura_common.tracing import generate_correlation_id

from tasks_api.api.dependencies import (
    build_immediate_notifications,
    get_audit_trail,
    get_notification_publisher,
    get_organizational_managers,
    get_session_factory,
    get_tasks_settings,
    get_user_directory,
)
from tasks_api.application.errors import DependencyUnavailableError
from tasks_api.application.reconcile_assignees import ReconcileAssignees
from tasks_api.domain.reassignment import WITHOUT_ACTIVE_OWNER
from tasks_api.infrastructure.json_logging import json_stdout_logger
from tasks_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

LOGGER_NAME = "tasks_api.jobs.reconcile_assignees"
SERVICE_NAME = "tasks-api"


def build_reconciliation() -> ReconcileAssignees:
    settings = get_tasks_settings()
    session_factory = get_session_factory()
    return ReconcileAssignees(
        unit_of_work=PostgresUnitOfWork(session_factory),
        audit_trail=get_audit_trail(),
        users=get_user_directory(),
        managers=get_organizational_managers(),
        # O aviso de atribuicao ao novo responsavel sai logo (SPEC-037, cenario 2.1).
        notifications=build_immediate_notifications(
            session_factory, get_notification_publisher(), settings.sura_env
        ),
    )


def main(
    reconciliation: ReconcileAssignees | None = None,
    logger: logging.Logger | None = None,
) -> int:
    settings = get_tasks_settings()
    logger = logger or json_stdout_logger(LOGGER_NAME)
    correlation_id = generate_correlation_id()
    reconciliation = reconciliation or build_reconciliation()

    def log(level: str, message: str, **fields: object) -> None:
        record = build_log_record(
            level=level,
            service=SERVICE_NAME,
            env=settings.sura_env,
            message=message,
            correlationId=correlation_id,
            **fields,
        )
        getattr(logger, level.lower())(json.dumps(record, ensure_ascii=False))

    try:
        report = reconciliation.run_pass(correlation_id)
    except DependencyUnavailableError as exc:
        log(
            "ERROR",
            "Reconciliacao interrompida: dependencia indisponivel",
            eventType="tasks_assignee_reconciliation_failed",
            dependency=exc.dependency,
        )
        return 1

    for task_id in report.without_active_owner:
        log(
            "WARNING",
            "Tarefa sem dono ativo: sem responsavel, quem criou nem gestor ativos",
            eventType=WITHOUT_ACTIVE_OWNER,
            taskId=task_id,
        )
    log(
        "WARNING" if report.without_active_owner or report.unknown_people else "INFO",
        "Passagem da reconciliacao concluida",
        eventType="tasks_assignee_reconciliation_finished",
        checkedTasks=report.checked_tasks,
        reassigned=report.reassigned,
        deleted=report.deleted,
        linksUpdated=report.links_updated,
        skippedChanged=report.skipped_changed,
        withoutActiveOwner=len(report.without_active_owner),
        unknownUserIds=list(report.unknown_people),
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
