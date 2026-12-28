"""Rotas HTTP de autenticacao."""

from __future__ import annotations

import hashlib
import logging
from collections.abc import Callable, Iterable
from typing import Annotated, Any

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    Header,
    Path,
    Request,
    Response,
    status,
)
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sura_common.responses import (
    ErrorResponse,
    SuccessResponse,
    build_error_response,
    build_success_response,
)

from auth_api.api.client_origin import CLIENT_ORIGIN_STATE, UNKNOWN_CLIENT_IP
from auth_api.api.dependencies import (
    get_auth_context_allowing_restricted_session,
    get_auth_service,
    get_auth_settings,
    get_authorization_service,
    get_correlation_id,
    get_current_access_token,
    get_current_auth_context,
    get_password_change_service,
    get_rate_limiter,
    get_service_token_service,
    get_temporary_password_service,
)
from auth_api.api.internal_auth import require_internal_consumer
from auth_api.api.schemas import (
    AuthorizationCacheInvalidationRequest,
    ChangePasswordRequest,
    LoginRequest,
    PasswordForgotRequest,
    RefreshTokenRequest,
    ResetPasswordRequest,
    ServiceTokenRequest,
    TemporaryPasswordIssueRequest,
    VerifyPasswordCodeRequest,
)
from auth_api.api.validation import (
    VALIDATION_ERROR_CODE,
    VALIDATION_ERROR_MESSAGE,
    StrictQueryRoute,
    validation_error_response,
)
from auth_api.application.auth_service import (
    AUTH_ACCESS_TOKEN_FAILED_CODE,
    AUTH_ACCESS_TOKEN_FAILED_MESSAGE,
    AUTH_RATE_LIMIT_EXCEEDED_CODE,
    AUTH_RATE_LIMIT_EXCEEDED_MESSAGE,
    AuthenticatedContext,
    AuthService,
    CurrentUser,
)
from auth_api.application.authorization_service import AuthorizationService
from auth_api.application.password_change_service import (
    PasswordChangeResult,
    PasswordChangeService,
)
from auth_api.application.ports.authorization import (
    AuthorizationCacheUnavailableError,
    AuthorizationUnavailableError,
    Permission,
    UserNotAuthorizableError,
)
from auth_api.application.ports.login_lockout import LoginLockoutUnavailableError
from auth_api.application.ports.password_code_failure_counter import (
    PasswordCodeFailureCounterUnavailableError,
)
from auth_api.application.ports.rate_limiter import RateLimiter
from auth_api.application.ports.user_directory import UserDirectoryUnavailableError
from auth_api.application.service_token_service import (
    ServiceAudienceNotRegisteredError,
    ServiceTokenFailedError,
    ServiceTokenService,
)
from auth_api.application.temporary_password_service import (
    TemporaryPasswordInvalidStateError,
    TemporaryPasswordService,
    TemporaryPasswordUserNotFoundError,
)
from auth_api.domain.email_fingerprint import email_fingerprint
from auth_api.domain.password_reset_request import CODE_RESEND_INTERVAL_SECONDS
from auth_api.settings import AuthSettings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"], route_class=StrictQueryRoute)

AUTH_RATE_LIMIT_UNAVAILABLE_CODE = "AUTH_RATE_LIMIT_UNAVAILABLE"
AUTH_RATE_LIMIT_UNAVAILABLE_MESSAGE = "Nao foi possivel validar tentativas agora."
SERVICE_UNAVAILABLE_CODE = "SERVICE_UNAVAILABLE"
SERVICE_UNAVAILABLE_MESSAGE = "Servico temporariamente indisponivel."
USER_NOT_FOUND_CODE = "USER_NOT_FOUND"
USER_NOT_FOUND_MESSAGE = "Usuario nao encontrado."
USER_INVALID_STATE_CODE = "USER_INVALID_STATE"
USER_INVALID_STATE_MESSAGE = "Esta acao nao esta disponivel para a situacao atual do usuario."
PASSWORD_CHANGED_MESSAGE = "Senha alterada com sucesso."
# Corpo ausente em `issueTemporaryPassword`: a finalidade e a do convite (ADR-056, item 3).
DEFAULT_TEMPORARY_PASSWORD_ISSUE = TemporaryPasswordIssueRequest()
# Recusa do pedido do token de servico, igual para segredo errado e servico nao cadastrado
# (ADR-031, ADR-019, SPEC-004).
AUTH_SERVICE_TOKEN_FAILED_CODE = "AUTH_SERVICE_TOKEN_FAILED"
AUTH_SERVICE_TOKEN_FAILED_MESSAGE = "Não foi possível autenticar o serviço."


@router.post("/login", response_model=None)
def login(
    request: LoginRequest,
    http_request: Request,
    background_tasks: BackgroundTasks,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    settings: Annotated[AuthSettings, Depends(get_auth_settings)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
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

    try:
        outcome = auth_service.login_with_lockout(
            request.email,
            request.password,
            device_identifier=request.deviceIdentifier,
            correlation_id=correlation_id,
        )
    # Sem o Servico de Usuarios ou o cache dos perfis, nenhum token e emitido
    # (ADR-025, ADR-007, TASK-AUTH-030, TASK-AUTH-018).
    except (UserDirectoryUnavailableError, AuthorizationUnavailableError):
        return _service_unavailable_response()
    # Sem o armazenamento do bloqueio, o login e recusado sem tentar a credencial (FR-006).
    except LoginLockoutUnavailableError:
        return _rate_limit_unavailable_response()

    # Bloqueio por identidade ou contagem no limite: 429 com o tempo que falta (R4).
    if outcome.retry_after_seconds is not None:
        return _rate_limit_exceeded_response(outcome.retry_after_seconds)

    # O aviso sai depois da resposta, para nao atrasar nem mudar a quinta recusa (R7).
    if outcome.lockout_notice is not None:
        background_tasks.add_task(auth_service.deliver_login_lockout_notice, outcome.lockout_notice)

    return _auth_http_response(outcome.response, _to_auth_token_payload)


@router.post("/password/forgot", response_model=None)
def forgot_password(
    request: PasswordForgotRequest,
    http_request: Request,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    settings: Annotated[AuthSettings, Depends(get_auth_settings)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> SuccessResponse | JSONResponse:
    """`forgotPassword`: envia o codigo de seis digitos, sem exigir autenticacao (ADR-014)."""

    # Reenvio so depois de 60 segundos, por e-mail, exista ele ou nao (TASK-AUTH-027).
    rate_limit_response = _enforce_rate_limit(
        rate_limiter,
        key=_password_forgot_resend_rate_limit_key(request.email),
        max_requests=1,
        window_seconds=CODE_RESEND_INTERVAL_SECONDS,
    )

    if rate_limit_response is not None:
        return rate_limit_response

    rate_limit_response = _enforce_password_forgot_rate_limits(
        rate_limiter,
        http_request=http_request,
        email=request.email,
        max_requests=settings.password_forgot_rate_limit_max_requests,
        window_seconds=settings.password_forgot_rate_limit_window_seconds,
    )

    if rate_limit_response is not None:
        return rate_limit_response

    try:
        response = auth_service.request_password_reset(
            request.email,
            correlation_id=correlation_id,
        )
    # Sem o Servico de Usuarios, nenhum codigo e enviado.
    except UserDirectoryUnavailableError:
        return _service_unavailable_response()
    # Sem o contador de codigos errados, o pedido nao segue (fail closed).
    except PasswordCodeFailureCounterUnavailableError:
        return _rate_limit_unavailable_response()

    return build_success_response(_to_password_forgot_payload(response["data"]))


@router.post("/password/verify-code", response_model=None)
def verify_password_code(
    request: VerifyPasswordCodeRequest,
    http_request: Request,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    settings: Annotated[AuthSettings, Depends(get_auth_settings)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> SuccessResponse | JSONResponse:
    """`verifyPasswordCode`: valida o codigo e emite o `resetToken` (ADR-014, TASK-AUTH-027)."""

    rate_limit_response = _enforce_rate_limit(
        rate_limiter,
        key=f"password_verify_code_ip:{_client_ip(http_request)}",
        max_requests=settings.password_verify_code_rate_limit_max_requests,
        window_seconds=settings.password_verify_code_rate_limit_window_seconds,
    )

    if rate_limit_response is None:
        rate_limit_response = _enforce_rate_limit(
            rate_limiter,
            key=f"password_verify_code_email:{email_fingerprint(request.email)}",
            max_requests=settings.password_verify_code_rate_limit_max_requests,
            window_seconds=settings.password_verify_code_rate_limit_window_seconds,
        )

    if rate_limit_response is not None:
        return rate_limit_response

    try:
        response = auth_service.verify_password_code(
            request.email,
            request.code,
            correlation_id=correlation_id,
        )
    # Sem o Servico de Usuarios, o codigo nao e conferido nem consome tentativa.
    except UserDirectoryUnavailableError:
        return _service_unavailable_response()
    # Sem o contador de codigos errados, nenhuma tentativa e conferida (fail closed).
    except PasswordCodeFailureCounterUnavailableError:
        return _rate_limit_unavailable_response()

    if response["success"]:
        return build_success_response(_to_verify_password_code_payload(response["data"]))

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=jsonable_encoder(response),
    )


@router.post("/password/reset", response_model=None)
def reset_password(
    request: ResetPasswordRequest,
    http_request: Request,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    settings: Annotated[AuthSettings, Depends(get_auth_settings)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> SuccessResponse | JSONResponse:
    """`resetPassword`: troca a senha com o `resetToken` de `verifyPasswordCode`."""

    rate_limit_response = _enforce_password_reset_rate_limits(
        rate_limiter,
        http_request=http_request,
        reset_token=request.resetToken,
        max_requests=settings.password_reset_rate_limit_max_requests,
        window_seconds=settings.password_reset_rate_limit_window_seconds,
    )

    if rate_limit_response is not None:
        return rate_limit_response

    try:
        response = auth_service.confirm_password_reset(
            request.resetToken,
            request.newPassword,
            correlation_id=correlation_id,
        )
    # A situacao atual tambem e conferida na confirmacao; sem ela, a senha nao muda.
    except UserDirectoryUnavailableError:
        return _service_unavailable_response()

    if response["success"]:
        return build_success_response(_to_password_reset_payload(response["data"]))

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=jsonable_encoder(response),
    )


@router.post("/password/change", response_model=None)
def change_password(
    request: ChangePasswordRequest,
    http_request: Request,
    auth_context: Annotated[
        AuthenticatedContext, Depends(get_auth_context_allowing_restricted_session)
    ],
    service: Annotated[
        PasswordChangeService, Depends(get_password_change_service)
    ],
    settings: Annotated[AuthSettings, Depends(get_auth_settings)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> SuccessResponse | JSONResponse:
    """`changePassword`: alteracao de senha pelo usuario autenticado.

    Na sessao restrita (`RN-AUTH-38`), e a troca obrigatoria do primeiro acesso, com a senha
    temporaria em `currentPassword` (TASK-AUTH-039, ADR-026). Na sessao comum, a senha atual
    e a definitiva, e as demais sessoes do usuario caem (TASK-AUTH-032).
    """

    rate_limit_response = _enforce_password_change_rate_limits(
        rate_limiter,
        http_request=http_request,
        user_id=auth_context.user_id,
        max_requests=settings.password_change_rate_limit_max_requests,
        window_seconds=settings.password_change_rate_limit_window_seconds,
    )

    if rate_limit_response is not None:
        return rate_limit_response

    try:
        result = service.change(
            auth_context,
            current_password=request.currentPassword,
            new_password=request.newPassword,
            correlation_id=correlation_id,
        )
    # A falha ja foi auditada, e nada mudou: a senha anterior e as sessoes continuam.
    except Exception:  # noqa: BLE001
        return _service_unavailable_response()

    if result == PasswordChangeResult.CHANGED:
        return build_success_response({"message": PASSWORD_CHANGED_MESSAGE})

    if result == PasswordChangeResult.SAME_AS_TEMPORARY_PASSWORD:
        return validation_error_response([{"loc": ("body", "newPassword")}])

    return _access_token_failed_response()


@router.post("/refresh", response_model=None)
def refresh(
    request: RefreshTokenRequest,
    http_request: Request,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    settings: Annotated[AuthSettings, Depends(get_auth_settings)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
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

    try:
        # O mesmo valor acompanha a identidade e a autorizacao (TASK-AUTH-038).
        response = auth_service.refresh(
            request.refreshToken,
            correlation_id=correlation_id,
        )
    except (UserDirectoryUnavailableError, AuthorizationUnavailableError):
        return _service_unavailable_response()

    return _auth_http_response(response, _to_auth_token_payload)


@router.get("/me", response_model=None)
def me(
    http_request: Request,
    auth_context: Annotated[
        AuthenticatedContext, Depends(get_auth_context_allowing_restricted_session)
    ],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> SuccessResponse | JSONResponse:
    """`getCurrentUser`: usuario e sessao do access token validado (TASK-AUTH-026).

    O usuario e o mesmo objeto `User` do login (ADR-013). O e-mail vem de `getUserIdentity`,
    sem cache (ADR-025); sem o Servico de Usuarios, a resposta e HTTP 503. Liberada a
    sessao restrita (`RN-AUTH-38`).
    """

    try:
        current_user = auth_service.get_current_user(
            auth_context,
            correlation_id=correlation_id,
        )
    except UserDirectoryUnavailableError:
        return _service_unavailable_response()

    if current_user is None:
        auth_service.record_access_token_validation_failure(
            "user_not_eligible",
            path=http_request.url.path,
            user_id=auth_context.user_id,
            session_id=auth_context.session_id,
            correlation_id=correlation_id,
        )
        return _access_token_failed_response()

    return build_success_response(_to_current_user_payload(auth_context, current_user))


@router.get("/me/permissions", response_model=None)
def my_permissions(
    http_request: Request,
    auth_context: Annotated[AuthenticatedContext, Depends(get_current_auth_context)],
    access_token: Annotated[str | None, Depends(get_current_access_token)],
    authorization_service: Annotated[AuthorizationService, Depends(get_authorization_service)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> SuccessResponse | JSONResponse:
    """`getCurrentUserPermissions`: permissoes efetivas do usuario (TASK-AUTH-018, ADR-019).

    Sem a resolucao, a resposta e HTTP 503, nunca uma lista concedida por omissao (ADR-007).
    """

    try:
        authorization = authorization_service.resolve(
            auth_context.user_id,
            correlation_id=correlation_id,
            access_token=access_token,
        )
    except AuthorizationUnavailableError:
        return _service_unavailable_response()
    except UserNotAuthorizableError:
        # O usuario nao existe mais ou nao tem acesso: a credencial deixa de valer.
        auth_service.record_access_token_validation_failure(
            "user_not_eligible",
            path=http_request.url.path,
            user_id=auth_context.user_id,
            session_id=auth_context.session_id,
            correlation_id=correlation_id,
        )
        return _access_token_failed_response()

    return build_success_response(
        {"permissions": [_to_permission_payload(permission) for permission in authorization.permissions]}
    )


@router.post("/logout", response_model=None)
def logout(
    auth_context: Annotated[
        AuthenticatedContext, Depends(get_auth_context_allowing_restricted_session)
    ],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> SuccessResponse | JSONResponse:
    """Revoga a sessao autenticada atual; liberada a sessao restrita (`RN-AUTH-38`)."""

    response = auth_service.logout(auth_context, correlation_id=correlation_id)

    return _auth_http_response(response, _to_logout_payload)


@router.post("/service-tokens", response_model=None)
def issue_service_token(
    request: ServiceTokenRequest,
    service: Annotated[ServiceTokenService, Depends(get_service_token_service)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> SuccessResponse | JSONResponse:
    """Operacao interna `issueServiceToken` (ADR-031, SPEC-004).

    Sem token de servico nem limite de requisicoes (pesquisa, R6): o chamador se autentica
    com o proprio identificador e o proprio segredo, no corpo.
    """

    try:
        issued = service.issue(
            request.serviceId,
            request.serviceSecret,
            request.audience,
            correlation_id=correlation_id,
        )
    except ServiceTokenFailedError:
        return _error_response(
            status.HTTP_401_UNAUTHORIZED,
            AUTH_SERVICE_TOKEN_FAILED_CODE,
            AUTH_SERVICE_TOKEN_FAILED_MESSAGE,
        )
    except ServiceAudienceNotRegisteredError:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=jsonable_encoder(
                build_error_response(
                    VALIDATION_ERROR_CODE,
                    VALIDATION_ERROR_MESSAGE,
                    {"field": "audience"},
                )
            ),
        )

    return build_success_response(
        {"serviceToken": issued.token, "tokenType": "Bearer", "expiresIn": issued.expires_in}
    )


@router.post(
    "/users/{userId}/sessions/revoke",
    response_model=None,
    dependencies=[Depends(require_internal_consumer("revokeUserSessions"))],
)
def revoke_user_sessions(
    user_id: Annotated[str, Path(alias="userId", min_length=1, max_length=255)],
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=255)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> SuccessResponse | JSONResponse:
    """Operacao interna: revoga todas as sessoes do usuario na inativacao (TASK-AUTH-031).

    Chamada apenas pelo Servico de Usuarios (ADR-025). A resposta e a mesma em toda
    repeticao, haja ou nao sessao ativa.
    """

    try:
        auth_service.revoke_user_on_inactivation(
            user_id,
            idempotency_key=idempotency_key,
            correlation_id=correlation_id,
        )
    # A falha ja foi auditada; o chamador nunca recebe uma confirmacao que nao ocorreu.
    except Exception:  # noqa: BLE001
        return _service_unavailable_response()

    return build_success_response({"userId": user_id})


@router.post(
    "/users/{userId}/temporary-password",
    response_model=None,
    dependencies=[Depends(require_internal_consumer("issueTemporaryPassword"))],
)
def issue_temporary_password(
    user_id: Annotated[str, Path(alias="userId", min_length=1, max_length=255)],
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=255)],
    service: Annotated[TemporaryPasswordService, Depends(get_temporary_password_service)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
    request: TemporaryPasswordIssueRequest = DEFAULT_TEMPORARY_PASSWORD_ISSUE,
) -> SuccessResponse | JSONResponse:
    """Operacao interna `issueTemporaryPassword` (TASK-AUTH-037, ADR-026, ADR-056).

    Chamada apenas pelo Servico de Usuarios no envio e no reenvio do convite e na
    reativacao. Sem corpo, a finalidade e a do convite. Devolve a validade em `expiresAt`,
    nunca a senha.
    """

    try:
        issued = service.issue(
            user_id,
            idempotency_key=idempotency_key,
            purpose=request.purpose,
            correlation_id=correlation_id,
        )
    except TemporaryPasswordUserNotFoundError:
        return _error_response(status.HTTP_404_NOT_FOUND, USER_NOT_FOUND_CODE, USER_NOT_FOUND_MESSAGE)
    except TemporaryPasswordInvalidStateError:
        return _error_response(
            status.HTTP_409_CONFLICT, USER_INVALID_STATE_CODE, USER_INVALID_STATE_MESSAGE
        )
    # Servico de Usuarios ou envio de e-mail fora: nenhuma senha nova ficou valida. Na
    # reativacao, a revogacao das sessoes vem depois do commit: se so ela falhar, a senha
    # definitiva ja foi apagada e a temporaria nova ja vale, com o usuario ainda inativo
    # no Servico de Usuarios. Repetir a mesma chave conclui a revogacao.
    except Exception:
        logger.warning("Falha ao emitir a senha temporaria.", exc_info=True)
        return _service_unavailable_response()

    return build_success_response(
        {"userId": user_id, "expiresAt": issued.expires_at.isoformat().replace("+00:00", "Z")}
    )


@router.post(
    "/users/{userId}/temporary-password/revoke",
    response_model=None,
    dependencies=[Depends(require_internal_consumer("revokeTemporaryPassword"))],
)
def revoke_temporary_password(
    user_id: Annotated[str, Path(alias="userId", min_length=1, max_length=255)],
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=255)],
    service: Annotated[TemporaryPasswordService, Depends(get_temporary_password_service)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> SuccessResponse | JSONResponse:
    """Operacao interna `revokeTemporaryPassword` (TASK-AUTH-037, ADR-026).

    Chamada apenas pelo Servico de Usuarios no cancelamento do convite. A resposta e a
    mesma em toda repeticao.
    """

    try:
        service.revoke(
            user_id,
            idempotency_key=idempotency_key,
            correlation_id=correlation_id,
        )
    # A falha ja foi auditada; o chamador nunca recebe uma confirmacao que nao ocorreu.
    except Exception:  # noqa: BLE001
        return _service_unavailable_response()

    return build_success_response({"userId": user_id})


@router.post(
    "/authorization-cache/invalidations",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    dependencies=[Depends(require_internal_consumer("invalidateAuthorizationCache"))],
)
def invalidate_authorization_cache(
    request: AuthorizationCacheInvalidationRequest,
    authorization_service: Annotated[AuthorizationService, Depends(get_authorization_service)],
) -> Response:
    """Operacao interna `invalidateAuthorizationCache` (TASK-AUTH-018, ADR-007, ADR-009).

    Chamada apenas pelo Servico de Usuarios depois de uma mudanca de perfis ou permissoes.
    Idempotente: invalidar um usuario sem cache nao e erro. Sem o Redis, responde HTTP 503,
    e o Servico de Usuarios nao conclui a mudanca.
    """

    try:
        if request.all:
            authorization_service.invalidate_all()
        else:
            authorization_service.invalidate_users(tuple(request.userIds or ()))
    except AuthorizationCacheUnavailableError:
        return _service_unavailable_response()

    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _service_unavailable_response() -> JSONResponse:
    return _error_response(
        status.HTTP_503_SERVICE_UNAVAILABLE,
        SERVICE_UNAVAILABLE_CODE,
        SERVICE_UNAVAILABLE_MESSAGE,
    )


def _rate_limit_unavailable_response() -> JSONResponse:
    return _error_response(
        status.HTTP_503_SERVICE_UNAVAILABLE,
        AUTH_RATE_LIMIT_UNAVAILABLE_CODE,
        AUTH_RATE_LIMIT_UNAVAILABLE_MESSAGE,
    )


def _error_response(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=jsonable_encoder(build_error_response(code=code, message=message)),
    )


def _access_token_failed_response() -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content=jsonable_encoder(
            build_error_response(
                code=AUTH_ACCESS_TOKEN_FAILED_CODE,
                message=AUTH_ACCESS_TOKEN_FAILED_MESSAGE,
            )
        ),
    )


def _auth_http_response(
    response: SuccessResponse | ErrorResponse,
    mapper: Callable[[dict[str, Any]], dict[str, Any]],
) -> SuccessResponse | JSONResponse:
    """Converte resposta interna no contrato HTTP."""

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
        return _rate_limit_unavailable_response()

    if result.allowed:
        return None

    return _rate_limit_exceeded_response(result.retry_after_seconds)


def _rate_limit_exceeded_response(retry_after_seconds: int) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content=jsonable_encoder(
            build_error_response(
                code=AUTH_RATE_LIMIT_EXCEEDED_CODE,
                message=AUTH_RATE_LIMIT_EXCEEDED_MESSAGE,
            )
        ),
        headers={"Retry-After": str(retry_after_seconds)},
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


def _enforce_password_change_rate_limits(
    rate_limiter: RateLimiter,
    *,
    http_request: Request,
    user_id: str,
    max_requests: int,
    window_seconds: int,
) -> JSONResponse | None:
    """Aplica rate limit por IP e por usuario do access token."""

    rate_limit_response = _enforce_rate_limit(
        rate_limiter,
        key=f"password_change_ip:{_client_ip(http_request)}",
        max_requests=max_requests,
        window_seconds=window_seconds,
    )

    if rate_limit_response is not None:
        return rate_limit_response

    return _enforce_rate_limit(
        rate_limiter,
        key=f"password_change_user:{user_id}",
        max_requests=max_requests,
        window_seconds=window_seconds,
    )


def _login_rate_limit_key(http_request: Request, email: str) -> str:
    """Monta a chave de login por origem e impressao digital do e-mail, sem PII (FR-007)."""

    normalized_email = email.strip().lower() or "email-ausente"

    return f"login:{_client_ip(http_request)}:{email_fingerprint(normalized_email)}"


def _password_forgot_ip_rate_limit_key(http_request: Request) -> str:
    """Monta chave de forgot password por IP."""

    return f"password_forgot_ip:{_client_ip(http_request)}"


def _password_forgot_email_rate_limit_key(email: str) -> str:
    """Monta chave de forgot password por fingerprint do e-mail normalizado, sem PII em claro."""

    normalized_email = email.strip().lower() or "email-ausente"

    return f"password_forgot_email:{email_fingerprint(normalized_email)}"


def _password_forgot_resend_rate_limit_key(email: str) -> str:
    """Monta a chave do intervalo de reenvio por fingerprint do e-mail normalizado."""

    normalized_email = email.strip().lower() or "email-ausente"

    return f"password_forgot_resend:{email_fingerprint(normalized_email)}"



def _token_flow_ip_rate_limit_key(flow: str, http_request: Request) -> str:
    """Monta chave geral por IP para fluxos baseados em refresh token."""

    return f"{flow}_ip:{_client_ip(http_request)}"


def _token_flow_rate_limit_key(flow: str, http_request: Request, token: str) -> str:
    """Monta chave de fluxo baseado em token sem armazenar token bruto."""

    return f"{flow}:{_client_ip(http_request)}:{_safe_token_fingerprint(token)}"


def _client_ip(http_request: Request) -> str:
    """Origem resolvida pelo middleware (SPEC-003, R8), a mesma gravada na auditoria."""

    origin = getattr(http_request.state, CLIENT_ORIGIN_STATE, None)

    if origin:
        return origin

    if http_request.client is None:
        return UNKNOWN_CLIENT_IP

    return http_request.client.host or UNKNOWN_CLIENT_IP


def _safe_token_fingerprint(token: str) -> str:
    """Gera fingerprint curto interno sem expor o token bruto."""

    return hashlib.sha256(token.encode("utf-8")).hexdigest()[:16]


def _to_auth_token_payload(data: dict[str, Any]) -> dict[str, Any]:
    """Converte payload interno de tokens para o formato publico."""

    payload = {
        "accessToken": data["access_token"],
        "refreshToken": data["refresh_token"],
        "tokenType": data["token_type"],
        "expiresIn": data["expires_in"],
        "refreshExpiresIn": data["refresh_expires_in"],
        "passwordChangeRequired": data["password_change_required"],
        "sessionInactivityTimeout": data["session_inactivity_timeout"],
        "sessionAbsoluteTimeout": data["session_absolute_timeout"],
    }

    if "user" in data:
        payload["user"] = _to_user_payload(
            user_id=data["user"]["id"],
            email=data["user"]["email"],
            roles=data["user"]["roles"],
        )

    return payload


def _to_user_payload(*, user_id: str, email: str, roles: Iterable[str]) -> dict[str, Any]:
    """Objeto `User` do contrato, unico para login e /auth/me (ADR-013, TASK-AUTH-026)."""

    return {"id": user_id, "email": email, "roles": list(roles)}


def _to_current_user_payload(
    auth_context: AuthenticatedContext,
    current_user: CurrentUser,
) -> dict[str, Any]:
    """Converte o contexto no payload de /api/v1/auth/me."""

    return {
        "user": _to_user_payload(
            user_id=current_user.user_id,
            email=current_user.email,
            roles=current_user.roles,
        ),
        "session": {
            "sessionId": auth_context.session_id,
            "sessionInactivityTimeout": auth_context.session_inactivity_timeout_seconds,
            "sessionAbsoluteTimeout": auth_context.session_absolute_timeout_seconds,
        },
    }


def _to_permission_payload(permission: Permission) -> dict[str, str]:
    """`Permission` do contrato: `scope` so aparece na permissao condicional."""

    if permission.scope is None:
        return {"code": permission.code}

    return {"code": permission.code, "scope": permission.scope}


def _to_logout_payload(data: dict[str, Any]) -> dict[str, Any]:
    """Converte payload interno de logout para o formato publico."""

    return {
        "loggedOut": data["logged_out"],
        "sessionId": data["session_id"],
    }


def _to_password_forgot_payload(data: dict[str, Any]) -> dict[str, Any]:
    """Converte payload interno de forgot password para o formato publico."""

    return {"message": data["message"]}


def _to_verify_password_code_payload(data: dict[str, Any]) -> dict[str, Any]:
    """Converte payload interno de `verifyPasswordCode` para o formato publico."""

    return {"resetToken": data["reset_token"], "expiresIn": data["expires_in"]}


def _to_password_reset_payload(data: dict[str, Any]) -> dict[str, Any]:
    """Converte payload interno de reset de senha para o formato publico."""

    return {"message": data["message"]}
