"""Rotas da central de notificacoes (SPEC-040, T069; D2, D10 e D11).

`listNotifications`, `getNotificationUnreadSummary`, `listUnreadNotificationItems`,
`markNotificationsAsRead` e `markAllNotificationsAsRead`. So autenticacao, sem
permissao: cada operacao atua so sobre os avisos de quem pede.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Body, Depends, Request
from sura_common.responses import SuccessResponse, build_success_response

from notifications_api.api.dependencies import (
    get_clock,
    get_current_user_id,
    get_notifications_settings,
    get_unit_of_work,
)
from notifications_api.api.routes.common import API_PREFIX
from notifications_api.api.schemas import (
    ListNotificationsQuery,
    MarkNotificationsAsReadInput,
    UnreadItemsQuery,
    present_page,
    present_summary,
    present_unread_items,
)
from notifications_api.api.validation import NoQuery, validate_query
from notifications_api.application.errors import InvalidFieldError
from notifications_api.application.notification_center import NotificationCenter
from notifications_api.application.ports.repositories import UnitOfWork
from notifications_api.settings import NotificationsSettings

router = APIRouter(prefix=API_PREFIX, tags=["Central"])
REASON_REQUIRED = "required"
REASON_INVALID_FORMAT = "invalid_format"


def get_notification_center(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    clock: Annotated[Callable[[], datetime], Depends(get_clock)],
    settings: Annotated[NotificationsSettings, Depends(get_notifications_settings)],
) -> NotificationCenter:
    return NotificationCenter(unit_of_work, clock, settings.retention_days)


Center = Annotated[NotificationCenter, Depends(get_notification_center)]
UserId = Annotated[str, Depends(get_current_user_id)]


@router.get("/notifications", operation_id="listNotifications")
def list_notifications(request: Request, user_id: UserId, center: Center) -> SuccessResponse:
    """Avisos de quem pede, do mais novo para o mais antigo, com cursor (D10)."""

    query = validate_query(ListNotificationsQuery, request)
    return build_success_response(present_page(center.list(user_id, query.cursor, query.limit)))


@router.get("/notifications/unread-summary", operation_id="getNotificationUnreadSummary")
def get_unread_summary(request: Request, user_id: UserId, center: Center) -> SuccessResponse:
    """Total de nao lidos e a divisao por modulo, com os itens distintos (D10)."""

    validate_query(NoQuery, request)
    return build_success_response(present_summary(center.summary(user_id)))


@router.get("/notifications/unread-items", operation_id="listUnreadNotificationItems")
def list_unread_items(request: Request, user_id: UserId, center: Center) -> SuccessResponse:
    """Itens do modulo com aviso nao lido, ate 500 (D10 e D11)."""

    query = validate_query(UnreadItemsQuery, request)
    return build_success_response(present_unread_items(center.unread_items(user_id, query.module)))


@router.post("/notifications/read", operation_id="markNotificationsAsRead")
def mark_notifications_as_read(
    request: Request,
    user_id: UserId,
    center: Center,
    body: Annotated[MarkNotificationsAsReadInput, Body()],
) -> SuccessResponse:
    """Marca por aviso ou por item; devolve o contador ja atualizado (D11)."""

    validate_query(NoQuery, request)
    fields = body.model_fields_set
    if not fields:
        raise InvalidFieldError("notificationIds", REASON_REQUIRED)
    if len(fields) > 1:
        # Exatamente uma das duas formas (`maxProperties: 1` do contrato).
        raise InvalidFieldError("items", REASON_INVALID_FORMAT)

    if body.items is not None:
        unread = center.mark_by_items(user_id, body.items.module, body.items.itemIds)
    else:
        unread = center.mark_by_ids(user_id, body.notificationIds)
    return build_success_response({"unreadCount": unread})


@router.post("/notifications/read-all", operation_id="markAllNotificationsAsRead")
def mark_all_notifications_as_read(
    request: Request, user_id: UserId, center: Center
) -> SuccessResponse:
    """Marca todos os nao lidos de quem pede; sem corpo."""

    validate_query(NoQuery, request)
    return build_success_response({"unreadCount": center.mark_all(user_id)})
