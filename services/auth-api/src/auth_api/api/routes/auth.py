"""Rotas HTTP de autenticacao."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sura_common.responses import SuccessResponse

from auth_api.api.dependencies import get_logout_service
from auth_api.api.schemas.logout import (
    LogoutErrorResponse,
    LogoutRequest,
    LogoutSuccessResponse,
)
from auth_api.application.services.logout_service import LogoutService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/logout",
    response_model=LogoutSuccessResponse | LogoutErrorResponse,
    responses={status.HTTP_401_UNAUTHORIZED: {"model": LogoutErrorResponse}},
)
def logout(
    request: LogoutRequest,
    logout_service: Annotated[LogoutService, Depends(get_logout_service)],
) -> SuccessResponse | JSONResponse:
    """Encerra a sessao associada ao refresh token informado."""

    response = logout_service.logout(request.refresh_token)
    if response["success"]:
        return response

    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content=response,
    )
