"""Rota interna `publishNotifications` do contrato de Notificacoes (SPEC-040, T028; D3).

Consumo interno (ADR-031): o gateway responde 404 a `/api/v1/notifications/events`, e o
servico so aceita o token de servico dos consumidores do contrato.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Body, Depends, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sura_common.responses import build_success_response

from notifications_api.api.dependencies import get_catalog, get_clock, get_unit_of_work
from notifications_api.api.internal_auth import require_internal_consumer
from notifications_api.api.routes.common import API_PREFIX
from notifications_api.api.schemas import (
    PublishNotificationsInput,
    present_publish_results,
)
from notifications_api.api.validation import NoQuery, validate_query
from notifications_api.application.ports.repositories import UnitOfWork
from notifications_api.application.publish_notifications import PublishNotifications
from notifications_api.domain.catalog import Catalog

router = APIRouter(prefix=API_PREFIX, tags=["Interno"])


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
) -> JSONResponse:
    """Grava os eventos e responde 202, com um resultado por evento, na ordem do pedido."""

    validate_query(NoQuery, request)
    results = use_case([event.to_command() for event in body.events], consumer)

    return JSONResponse(
        status_code=status.HTTP_202_ACCEPTED,
        content=jsonable_encoder(build_success_response(present_publish_results(results))),
    )
