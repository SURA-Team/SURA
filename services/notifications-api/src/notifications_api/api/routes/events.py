"""Rota interna `publishNotifications` do contrato de Notificacoes (SPEC-040, T028; D3).

Consumo interno (ADR-031): o gateway responde 404 a `/api/v1/notifications/events`, e o
servico so aceita o token de servico dos consumidores do contrato.

Depois do 202, o despacho dos eventos aceitos comeca em segundo plano, no proprio
processo (T045; D4 e SC-002). Se ele falhar ou o processo cair, o laco
`notifications-dispatch` pega o evento na passagem seguinte.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Callable
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Body, Depends, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sura_common.logging import build_log_record
from sura_common.responses import build_success_response

from notifications_api.api.dependencies import (
    get_catalog,
    get_clock,
    get_correlation_id,
    get_dispatcher,
    get_notifications_settings,
    get_unit_of_work,
)
from notifications_api.api.internal_auth import require_internal_consumer
from notifications_api.api.routes.common import API_PREFIX
from notifications_api.api.schemas import (
    PublishNotificationsInput,
    present_publish_results,
)
from notifications_api.api.validation import NoQuery, validate_query
from notifications_api.application.dispatch_notifications import DispatchNotifications
from notifications_api.application.ports.repositories import UnitOfWork
from notifications_api.application.publish_notifications import PublishNotifications
from notifications_api.domain.catalog import Catalog
from notifications_api.infrastructure.json_logging import json_stdout_logger
from notifications_api.settings import NotificationsSettings

router = APIRouter(prefix=API_PREFIX, tags=["Interno"])
LOGGER_NAME = "notifications_api.dispatch"


def get_publish_notifications(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    catalog: Annotated[Catalog, Depends(get_catalog)],
    clock: Annotated[Callable[[], datetime], Depends(get_clock)],
) -> PublishNotifications:
    return PublishNotifications(unit_of_work, catalog, clock)


@router.post(
    "/notifications/events",
    operation_id="publishNotifications",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=None,
)
def publish_notifications(
    request: Request,
    consumer: Annotated[
        str | None, Depends(require_internal_consumer("publishNotifications"))
    ],
    body: Annotated[PublishNotificationsInput, Body()],
    use_case: Annotated[PublishNotifications, Depends(get_publish_notifications)],
    dispatcher: Annotated[DispatchNotifications, Depends(get_dispatcher)],
    settings: Annotated[NotificationsSettings, Depends(get_notifications_settings)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
    background_tasks: BackgroundTasks,
) -> JSONResponse:
    """Grava os eventos e responde 202, com um resultado por evento, na ordem do pedido."""

    validate_query(NoQuery, request)
    results = use_case([event.to_command() for event in body.events], consumer)
    accepted = [result.event_id for result in results if result.event_id is not None]
    if accepted:
        background_tasks.add_task(
            dispatch_now, dispatcher, accepted, correlation_id, settings.sura_env
        )

    return JSONResponse(
        status_code=status.HTTP_202_ACCEPTED,
        content=jsonable_encoder(build_success_response(present_publish_results(results))),
    )


def dispatch_now(
    dispatcher: DispatchNotifications,
    event_ids: list[uuid.UUID],
    correlation_id: str,
    env: str,
) -> None:
    """Despacho imediato dos eventos aceitos; qualquer falha fica para o laco (D4)."""

    try:
        dispatcher.run_pass(correlation_id, event_ids=event_ids)
    except Exception as exc:  # noqa: BLE001 - o evento continua gravado e sera repetido
        record = build_log_record(
            level="ERROR",
            service="notifications-api",
            env=env,
            message="Despacho imediato falhou; o laco repete o evento",
            eventType="notification_dispatch_failed",
            correlationId=correlation_id,
            events=len(event_ids),
            errorType=type(exc).__name__,
        )
        json_stdout_logger(LOGGER_NAME).error(json.dumps(record, ensure_ascii=False))
