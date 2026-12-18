"""Rotina `chat-member-reconciliation` (pesquisa da SPEC-022, R3).

Cada execucao faz uma passagem e termina, com as mesmas variaveis do servico:

    python -m chat_api.jobs.reconcile_members

O agendamento fica com quem executa: no Compose, um laco que repete a cada
`CHAT_RECONCILIATION_INTERVAL_SECONDS` (padrao 900), como o `files-quarantine`. A saida e
uma linha JSON com o resumo da passagem. O codigo de saida e 1 quando o Servico de
Usuarios nao respondeu ou algum colaborador falhou; ele volta na passagem seguinte. Desde
a SPEC-026, a passagem tambem confere a situacao das propriedades dos canais em Estrutura
Organizacional (aviso CHAT 22.19); sem resposta dela ou com falha num canal, o codigo de
saida tambem e 1.
"""

from __future__ import annotations

import json
import logging
import sys

from sura_common.logging import build_log_record
from sura_common.tracing import generate_correlation_id

from chat_api.api.dependencies import (
    build_internal_caller,
    get_chat_settings,
    get_session_factory,
    get_user_directory,
)
from chat_api.application.errors import DependencyUnavailableError
from chat_api.application.member_reconciliation import MemberReconciliation
from chat_api.application.member_sync_service import MemberSyncService
from chat_api.application.realtime_connection_service import RealtimeConnectionService
from chat_api.infrastructure.clients.org_api_structure_lookup import (
    OrgApiStructureLookupClient,
)
from chat_api.infrastructure.clients.service_token import ORG_AUDIENCE
from chat_api.infrastructure.json_logging import json_stdout_logger
from chat_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork
from chat_api.infrastructure.realtime.realtime_log import RealtimeLog

LOGGER_NAME = "chat_api.jobs.reconcile_members"
SERVICE_NAME = "chat-api"


def build_reconciliation() -> MemberReconciliation:
    settings = get_chat_settings()
    unit_of_work = PostgresUnitOfWork(get_session_factory())
    # Quem a passagem inativa tem as conexoes em tempo real fechadas (SPEC-024, FR-008).
    member_sync = MemberSyncService(
        unit_of_work,
        connections=RealtimeConnectionService(
            unit_of_work, public_url=settings.realtime_public_url
        ),
        log=RealtimeLog(env=settings.sura_env),
    )
    return MemberReconciliation(
        users=get_user_directory(),
        unit_of_work=unit_of_work,
        member_sync=member_sync,
        # Sem o cache dos perfis: o passo das propriedades le a situacao de agora.
        structure=OrgApiStructureLookupClient(
            build_internal_caller("org-api", settings.org_api, settings.sura_env, ORG_AUDIENCE)
        ),
    )


def main(
    reconciliation: MemberReconciliation | None = None,
    logger: logging.Logger | None = None,
) -> int:
    settings = get_chat_settings()
    logger = logger or json_stdout_logger(LOGGER_NAME)
    correlation_id = generate_correlation_id()
    reconciliation = reconciliation or build_reconciliation()

    try:
        report = reconciliation.run_pass(correlation_id)
    except DependencyUnavailableError as exc:
        logger.error(
            json.dumps(
                build_log_record(
                    level="ERROR",
                    service=SERVICE_NAME,
                    env=settings.sura_env,
                    message="Reconciliacao interrompida: dependencia indisponivel",
                    eventType="chat_member_reconciliation_failed",
                    dependency=exc.dependency,
                    correlationId=correlation_id,
                ),
                ensure_ascii=False,
            )
        )
        return 1

    failed = bool(
        report.failures or report.property_failures or report.property_lookup_unavailable
    )
    logger.info(
        json.dumps(
            build_log_record(
                level="WARNING" if failed else "INFO",
                service=SERVICE_NAME,
                env=settings.sura_env,
                message="Passagem da reconciliacao concluida",
                eventType="chat_member_reconciliation_finished",
                checked=report.checked,
                changed=report.changed,
                inactivated=report.inactivated,
                unchangedOtherStatus=report.unchanged_other_status,
                expiredTicketsDeleted=report.expired_tickets_deleted,
                expiredLinkPreviewsDeleted=report.expired_link_previews_deleted,
                failures=len(report.failures),
                failedUserIds=[user_id for user_id, _ in report.failures],
                propertyChannelsChecked=report.property_channels_checked,
                propertiesInactivated=report.properties_inactivated,
                propertiesReactivated=report.properties_reactivated,
                propertyFailures=report.property_failures,
                propertyLookupUnavailable=report.property_lookup_unavailable,
                correlationId=correlation_id,
            ),
            ensure_ascii=False,
        )
    )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
