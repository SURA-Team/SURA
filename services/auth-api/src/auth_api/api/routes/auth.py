"""Rotas HTTP de autenticacao."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from fastapi import APIRouter, Depends, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sura_common.responses import ErrorResponse, SuccessResponse, build_success_response

from auth_api.api.dependencies import get_auth_service
from auth_api.api.schemas import LoginRequest, RefreshTokenRequest
from auth_api.application.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=None)
def login(
    request: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> SuccessResponse | JSONResponse:
    """Autentica usuario e retorna tokens vinculados a sessao."""

    response = auth_service.login(request.Email, request.Password)

    return _auth_http_response(response, _to_auth_token_payload)


@router.post("/refresh", response_model=None)
def refresh(
    request: RefreshTokenRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> SuccessResponse | JSONResponse:
    """Rotaciona refresh token e emite novo access token."""

    response = auth_service.refresh(request.RefreshToken)

    return _auth_http_response(response, _to_auth_token_payload)


@router.post("/session/confirm-activity", response_model=None)
def confirm_activity(
    request: RefreshTokenRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> SuccessResponse | JSONResponse:
    """Confirma atividade de sessao sem gerar ou rotacionar tokens."""

    response = auth_service.confirm_activity_with_refresh_token(request.RefreshToken)

    return _auth_http_response(response, _to_session_activity_payload)


def _auth_http_response(
    response: SuccessResponse | ErrorResponse,
    mapper: Callable[[dict[str, Any]], dict[str, Any]],
) -> SuccessResponse | JSONResponse:
    """Converte resposta interna em contrato HTTP PascalCase."""

    if response["success"]:
        return build_success_response(mapper(response["data"]))

    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content=jsonable_encoder(response),
    )


def _to_auth_token_payload(data: dict[str, Any]) -> dict[str, Any]:
    """Converte payload interno de tokens para PascalCase."""

    payload = {
        "AccessToken": data["access_token"],
        "RefreshToken": data["refresh_token"],
        "TokenType": data["token_type"],
        "ExpiresIn": data["expires_in"],
        "RefreshExpiresIn": data["refresh_expires_in"],
        "SessionExpiresAt": data["session_expires_at"],
        "SessionExpiresIn": data["session_expires_in"],
        "ActivityPromptAfter": data["activity_prompt_after"],
        "RequiresActivityConfirmation": data["requires_activity_confirmation"],
    }

    if "user" in data:
        payload["User"] = {
            "Id": data["user"]["id"],
            "Email": data["user"]["email"],
        }

    return payload


def _to_session_activity_payload(data: dict[str, Any]) -> dict[str, Any]:
    """Converte payload interno de sessao para PascalCase."""

    return {
        "SessionExpiresAt": data["session_expires_at"],
        "SessionExpiresIn": data["session_expires_in"],
        "ActivityPromptAfter": data["activity_prompt_after"],
        "RequiresActivityConfirmation": data["requires_activity_confirmation"],
    }
