"""Rotas HTTP de autenticacao."""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException, Path, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sura_common.responses import (
    ErrorResponse,
    SuccessResponse,
    build_error_response,
    build_success_response,
)

from auth_api.api.dependencies import (
    get_auth_service,
    get_auth_settings,
    get_current_auth_context,
    get_rate_limiter,
)
from auth_api.api.schemas import (
    LoginRequest,
    PasswordForgotRequest,
    PasswordResetRequest,
    RefreshTokenRequest,
)
from auth_api.application.auth_service import AuthenticatedContext, AuthService
from auth_api.application.ports.rate_limiter import RateLimiter
from auth_api.settings import AuthSettings

router = APIRouter(prefix="/auth", tags=["auth"])

AUTH_RATE_LIMIT_EXCEEDED_CODE = "AUTH_RATE_LIMIT_EXCEEDED"
AUTH_RATE_LIMIT_EXCEEDED_MESSAGE = "Muitas tentativas. Tente novamente mais tarde."
AUTH_RATE_LIMIT_UNAVAILABLE_CODE = "AUTH_RATE_LIMIT_UNAVAILABLE"
AUTH_RATE_LIMIT_UNAVAILABLE_MESSAGE = "Nao foi possivel validar tentativas agora."
SERVICE_UNAVAILABLE_CODE = "SERVICE_UNAVAILABLE"
SERVICE_UNAVAILABLE_MESSAGE = "Servico temporariamente indisponivel."
# Ate o ADR de autenticacao entre servicos, operacoes internas nao saem do ambiente local.
INTERNAL_OPERATION_ENVIRONMENTS = frozenset({"local", "test"})


@router.post("/login", response_model=None)
def login(
    request: LoginRequest,
    http_request: Request,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    settings: Annotated[AuthSettings, Depends(get_auth_settings)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
) -> SuccessResponse | JSONResponse:
    """Autentica usuario e retorna tokens vinculados a sessao."""

    rate_limit_response = _enforce_rate_limit(
        rate_limiter,
        key=_login_rate_limit_key(http_request, request.email),
        max_requests=settings.login_rate_limit_max_requests,
        window_seconds=settings.login_rate_limit_window_seconds,
    )

    if rate_limit_response is not None:
        return rate_limit_response

    response = auth_service.login(
        request.email,
        request.password,
        device_identifier=request.deviceIdentifier,
    )

    return _auth_http_response(response, _to_auth_token_payload)


@router.post("/password/forgot", response_model=None)
def forgot_password(
    request: PasswordForgotRequest,
    http_request: Request,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    settings: Annotated[AuthSettings, Depends(get_auth_settings)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
) -> SuccessResponse | JSONResponse:
    """Solicita reset de senha sem exigir autenticacao."""

    rate_limit_response = _enforce_password_forgot_rate_limits(
        rate_limiter,
        http_request=http_request,
        email=request.Email,
        max_requests=settings.password_forgot_rate_limit_max_requests,
        window_seconds=settings.password_forgot_rate_limit_window_seconds,
    )

    if rate_limit_response is not None:
        return rate_limit_response

    response = auth_service.request_password_reset(request.Email)

    return build_success_response(_to_password_forgot_payload(response["data"]))


@router.post("/password/reset", response_model=None)
def reset_password(
    request: PasswordResetRequest,
    http_request: Request,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    settings: Annotated[AuthSettings, Depends(get_auth_settings)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
) -> SuccessResponse | JSONResponse:
    """Confirma reset de senha com token recebido por e-mail."""

    rate_limit_response = _enforce_password_reset_rate_limits(
        rate_limiter,
        http_request=http_request,
        reset_token=request.ResetToken,
        max_requests=settings.password_reset_rate_limit_max_requests,
        window_seconds=settings.password_reset_rate_limit_window_seconds,
    )

    if rate_limit_response is not None:
        return rate_limit_response

    response = auth_service.confirm_password_reset(request.ResetToken, request.NewPassword)

    if response["success"]:
        return build_success_response(_to_password_reset_payload(response["data"]))

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=jsonable_encoder(response),
    )


@router.post("/refresh", response_model=None)
def refresh(
    request: RefreshTokenRequest,
    http_request: Request,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    settings: Annotated[AuthSettings, Depends(get_auth_settings)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
) -> SuccessResponse | JSONResponse:
    """Rotaciona refresh token e emite novo access token."""

    rate_limit_response = _enforce_token_flow_rate_limits(
        rate_limiter,
        flow="refresh",
        http_request=http_request,
        token=request.refreshToken,
        ip_max_requests=settings.refresh_ip_rate_limit_max_requests,
        ip_window_seconds=settings.refresh_ip_rate_limit_window_seconds,
        token_max_requests=settings.refresh_rate_limit_max_requests,
        token_window_seconds=settings.refresh_rate_limit_window_seconds,
    )

    if rate_limit_response is not None:
        return rate_limit_response

    response = auth_service.refresh(request.refreshToken)

    return _auth_http_response(response, _to_auth_token_payload)


@router.get("/me", response_model=None)
def me(
    auth_context: Annotated[AuthenticatedContext, Depends(get_current_auth_context)],
) -> SuccessResponse:
    """Retorna usuario e sessao associados ao access token validado."""

    return build_success_response(_to_current_user_payload(auth_context))


@router.post("/logout", response_model=None)
def logout(
    auth_context: Annotated[AuthenticatedContext, Depends(get_current_auth_context)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> SuccessResponse | JSONResponse:
    """Revoga a sessao autenticada atual."""

    response = auth_service.logout(auth_context)

    return _auth_http_response(response, _to_logout_payload)


def _require_internal_operation_environment(
    settings: Annotated[AuthSettings, Depends(get_auth_settings)],
) -> None:
    """Fora dos ambientes permitidos, a operacao interna responde como rota inexistente."""

    if settings.sura_env not in INTERNAL_OPERATION_ENVIRONMENTS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)


@router.post(
    "/users/{user_id}/sessions/revoke",
    response_model=None,
    dependencies=[Depends(_require_internal_operation_environment)],
)
def revoke_user_sessions(
    user_id: Annotated[str, Path(min_length=1, max_length=255)],
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=255)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> SuccessResponse | JSONResponse:
    """Operacao interna: revoga todas as sessoes do usuario na inativacao (TASK-AUTH-031).

    Chamada apenas pelo Servico de Usuarios (ADR-025). A resposta e a mesma em toda
    repeticao, haja ou nao sessao ativa.
    """

    try:
        auth_service.revoke_user_on_inactivation(user_id, idempotency_key=idempotency_key)
    # A falha ja foi auditada; o chamador nunca recebe uma confirmacao que nao ocorreu.
    except Exception:  # noqa: BLE001
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=jsonable_encoder(
                build_error_response(
                    code=SERVICE_UNAVAILABLE_CODE,
                    message=SERVICE_UNAVAILABLE_MESSAGE,
                )
            ),
        )

    return build_success_response({"userId": user_id})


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


def _enforce_rate_limit(
    rate_limiter: RateLimiter,
    *,
    key: str,
    max_requests: int,
    window_seconds: int,
) -> JSONResponse | None:
    """Aplica rate limit e monta resposta segura quando excedido."""

    try:
        result = rate_limiter.hit(
            key,
            max_requests=max_requests,
            window_seconds=window_seconds,
        )
    # Qualquer falha do backend de rate limit bloqueia a requisicao com 503 (fail closed).
    except Exception:  # noqa: BLE001
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=jsonable_encoder(
                build_error_response(
                    code=AUTH_RATE_LIMIT_UNAVAILABLE_CODE,
                    message=AUTH_RATE_LIMIT_UNAVAILABLE_MESSAGE,
                )
            ),
        )

    if result.allowed:
        return None

    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content=jsonable_encoder(
            build_error_response(
                code=AUTH_RATE_LIMIT_EXCEEDED_CODE,
                message=AUTH_RATE_LIMIT_EXCEEDED_MESSAGE,
            )
        ),
        headers={"Retry-After": str(result.retry_after_seconds)},
    )


def _enforce_token_flow_rate_limits(
    rate_limiter: RateLimiter,
    *,
    flow: str,
    http_request: Request,
    token: str,
    ip_max_requests: int,
    ip_window_seconds: int,
    token_max_requests: int,
    token_window_seconds: int,
) -> JSONResponse | None:
    """Aplica limite grosso por IP antes do limite por fingerprint do token."""

    rate_limit_response = _enforce_rate_limit(
        rate_limiter,
        key=_token_flow_ip_rate_limit_key(flow, http_request),
        max_requests=ip_max_requests,
        window_seconds=ip_window_seconds,
    )

    if rate_limit_response is not None:
        return rate_limit_response

    return _enforce_rate_limit(
        rate_limiter,
        key=_token_flow_rate_limit_key(flow, http_request, token),
        max_requests=token_max_requests,
        window_seconds=token_window_seconds,
    )


def _enforce_password_reset_rate_limits(
    rate_limiter: RateLimiter,
    *,
    http_request: Request,
    reset_token: str,
    max_requests: int,
    window_seconds: int,
) -> JSONResponse | None:
    """Aplica rate limit por IP e por fingerprint do token de reset."""

    rate_limit_response = _enforce_rate_limit(
        rate_limiter,
        key=f"password_reset_ip:{_client_ip(http_request)}",
        max_requests=max_requests,
        window_seconds=window_seconds,
    )

    if rate_limit_response is not None:
        return rate_limit_response

    return _enforce_rate_limit(
        rate_limiter,
        key=f"password_reset:{_client_ip(http_request)}:{_safe_token_fingerprint(reset_token)}",
        max_requests=max_requests,
        window_seconds=window_seconds,
    )


def _enforce_password_forgot_rate_limits(
    rate_limiter: RateLimiter,
    *,
    http_request: Request,
    email: str,
    max_requests: int,
    window_seconds: int,
) -> JSONResponse | None:
    """Aplica rate limit por IP e por e-mail normalizado."""

    rate_limit_response = _enforce_rate_limit(
        rate_limiter,
        key=_password_forgot_ip_rate_limit_key(http_request),
        max_requests=max_requests,
        window_seconds=window_seconds,
    )

    if rate_limit_response is not None:
        return rate_limit_response

    return _enforce_rate_limit(
        rate_limiter,
        key=_password_forgot_email_rate_limit_key(email),
        max_requests=max_requests,
        window_seconds=window_seconds,
    )


def _login_rate_limit_key(http_request: Request, email: str) -> str:
    """Monta chave de login sem incluir senha."""

    normalized_email = email.strip().lower() or "email-ausente"

    return f"login:{_client_ip(http_request)}:{normalized_email}"


def _password_forgot_ip_rate_limit_key(http_request: Request) -> str:
    """Monta chave de forgot password por IP."""

    return f"password_forgot_ip:{_client_ip(http_request)}"


def _password_forgot_email_rate_limit_key(email: str) -> str:
    """Monta chave de forgot password por fingerprint do e-mail normalizado, sem PII em claro."""

    normalized_email = email.strip().lower() or "email-ausente"

    return f"password_forgot_email:{_safe_email_fingerprint(normalized_email)}"


def _safe_email_fingerprint(email: str) -> str:
    """Gera fingerprint estavel do e-mail normalizado sem expor o valor em claro."""

    return hashlib.sha256(email.encode("utf-8")).hexdigest()


def _token_flow_ip_rate_limit_key(flow: str, http_request: Request) -> str:
    """Monta chave geral por IP para fluxos baseados em refresh token."""

    return f"{flow}_ip:{_client_ip(http_request)}"


def _token_flow_rate_limit_key(flow: str, http_request: Request, token: str) -> str:
    """Monta chave de fluxo baseado em token sem armazenar token bruto."""

    return f"{flow}:{_client_ip(http_request)}:{_safe_token_fingerprint(token)}"


def _client_ip(http_request: Request) -> str:
    """Retorna IP observado diretamente pelo ASGI/TestClient."""

    if http_request.client is None:
        return "unknown"

    return http_request.client.host or "unknown"


def _safe_token_fingerprint(token: str) -> str:
    """Gera fingerprint curto interno sem expor o token bruto."""

    return hashlib.sha256(token.encode("utf-8")).hexdigest()[:16]


def _to_auth_token_payload(data: dict[str, Any]) -> dict[str, Any]:
    """Converte payload interno de tokens para o formato publico.

    Os campos de token seguem o camelCase do contrato (TASK-AUTH-016); os campos de
    janela de sessao continuam em PascalCase ate a TASK-AUTH-015.
    """

    payload = {
        "accessToken": data["access_token"],
        "refreshToken": data["refresh_token"],
        "tokenType": data["token_type"],
        "expiresIn": data["expires_in"],
        "refreshExpiresIn": data["refresh_expires_in"],
        "sessionInactivityTimeout": data["session_inactivity_timeout"],
        "sessionAbsoluteTimeout": data["session_absolute_timeout"],
    }

    if "user" in data:
        payload["user"] = {
            "id": data["user"]["id"],
            "email": data["user"]["email"],
        }

    return payload


def _to_current_user_payload(auth_context: AuthenticatedContext) -> dict[str, Any]:
    """Converte o contexto no payload de /auth/me; o que nao e janela de sessao segue em PascalCase ate a TASK-AUTH-023."""

    return {
        "User": {
            "Id": auth_context.user_id,
            "Roles": list(auth_context.roles),
        },
        "Session": {
            "SessionId": auth_context.session_id,
            "sessionInactivityTimeout": auth_context.session_inactivity_timeout_seconds,
            "sessionAbsoluteTimeout": auth_context.session_absolute_timeout_seconds,
        },
    }


def _to_logout_payload(data: dict[str, Any]) -> dict[str, Any]:
    """Converte payload interno de logout para PascalCase."""

    return {
        "LoggedOut": data["logged_out"],
        "SessionId": data["session_id"],
    }


def _to_password_forgot_payload(data: dict[str, Any]) -> dict[str, Any]:
    """Converte payload interno de forgot password para PascalCase."""

    return {"Message": data["message"]}


def _to_password_reset_payload(data: dict[str, Any]) -> dict[str, Any]:
    """Converte payload interno de reset de senha para PascalCase."""

    return {"Message": data["message"]}
