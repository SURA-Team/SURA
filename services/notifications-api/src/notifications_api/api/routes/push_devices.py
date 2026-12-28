"""Rotas do aparelho para push: `registerPushDevice` e `removePushDevice` (T046; D9).

So autenticacao, sem permissao (D2). As duas respondem 204 sem corpo. A remocao do
aparelho de outra pessoa, ou inexistente, tambem responde 204, sem mudar nada e sem
revelar se ele existe. O `deviceIdentifier` vai no corpo, e nao no caminho, para nao
ficar nos logs de acesso.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Body, Depends, Request, Response, status

from notifications_api.api.dependencies import (
    get_clock,
    get_current_user_id,
    get_notifications_settings,
    get_unit_of_work,
)
from notifications_api.api.routes.common import API_PREFIX
from notifications_api.api.schemas import PushDeviceInput, PushDeviceRemovalInput
from notifications_api.api.validation import NoQuery, validate_query
from notifications_api.application.ports.repositories import UnitOfWork
from notifications_api.application.push_devices import PushDeviceCommand, PushDevices
from notifications_api.settings import NotificationsSettings

router = APIRouter(prefix=API_PREFIX, tags=["Aparelho"])


def get_push_devices(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    clock: Annotated[Callable[[], datetime], Depends(get_clock)],
    settings: Annotated[NotificationsSettings, Depends(get_notifications_settings)],
) -> PushDevices:
    return PushDevices(unit_of_work, clock, settings.device_ttl_days)


@router.put(
    "/notifications/push-device",
    operation_id="registerPushDevice",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def register_push_device(
    request: Request,
    user_id: Annotated[str, Depends(get_current_user_id)],
    body: Annotated[PushDeviceInput, Body()],
    push_devices: Annotated[PushDevices, Depends(get_push_devices)],
) -> Response:
    """Grava ou renova o registro do aparelho de quem pede, por 7 dias."""

    validate_query(NoQuery, request)
    push_devices.register(
        user_id,
        PushDeviceCommand(
            device_identifier=body.deviceIdentifier,
            platform=body.platform,
            push_token=body.pushToken,
        ),
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/notifications/push-device/remove",
    operation_id="removePushDevice",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def remove_push_device(
    request: Request,
    user_id: Annotated[str, Depends(get_current_user_id)],
    body: Annotated[PushDeviceRemovalInput, Body()],
    push_devices: Annotated[PushDevices, Depends(get_push_devices)],
) -> Response:
    """Apaga o registro do aparelho, so se for de quem pede."""

    validate_query(NoQuery, request)
    push_devices.remove(user_id, body.deviceIdentifier)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
