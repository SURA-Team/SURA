"""Ponto de entrada HTTP do auth-api."""

from __future__ import annotations

from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.background import BackgroundTask, BackgroundTasks
from starlette.responses import Response
from sura_common.responses import SuccessResponse, build_success_response

from auth_api.api.client_origin import (
    CLIENT_ORIGIN_STATE,
    parse_trusted_networks,
    resolve_client_ip,
)
from auth_api.api.dependencies import (
    AUTHENTICATED_ACTIVITY_RECORDER_STATE,
    AUTHENTICATED_SESSION_ID_STATE,
    AuthenticationRequiredError,
    PasswordChangeRequiredError,
    authentication_required_exception_handler,
    password_change_required_exception_handler,
)
from auth_api.api.internal_auth import (
    ServiceKeysNotLoadedError,
    ServiceNotAllowedError,
    ServiceTokenRejectedError,
    service_keys_not_loaded_exception_handler,
    service_not_allowed_exception_handler,
    service_token_rejected_exception_handler,
)
from auth_api.api.routes import auth_router, keys_router
from auth_api.api.validation import StrictQueryRoute, register_validation_error_handler
from auth_api.domain.request_origin import reset_client_ip, set_client_ip
from auth_api.settings import load_auth_settings

# Toda rota fica sob /api/v1, inclusive a documentacao, sem rota sem prefixo nem
# redirecionamento (ADR-012, TASK-AUTH-023).
API_V1_PREFIX = "/api/v1"

settings = load_auth_settings()
app = FastAPI(
    title="S.U.R.A. Auth API",
    version="0.0.1",
    openapi_url=f"{API_V1_PREFIX}/openapi.json",
    docs_url=f"{API_V1_PREFIX}/docs",
    redoc_url=f"{API_V1_PREFIX}/redoc",
)
# Rotas declaradas direto no app tambem recusam parametros de consulta desconhecidos (ADR-011).
app.router.route_class = StrictQueryRoute
# Redes dos proxies confiaveis para ler o `X-Forwarded-For` (SPEC-003, R8).
app.state.trusted_proxy_networks = parse_trusted_networks(settings.trusted_proxy_cidrs)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_allowed_origins),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
app.add_exception_handler(AuthenticationRequiredError, authentication_required_exception_handler)
app.add_exception_handler(PasswordChangeRequiredError, password_change_required_exception_handler)
# Token de servico nas operacoes internas (ADR-031, SPEC-004).
app.add_exception_handler(ServiceTokenRejectedError, service_token_rejected_exception_handler)
app.add_exception_handler(ServiceNotAllowedError, service_not_allowed_exception_handler)
app.add_exception_handler(ServiceKeysNotLoadedError, service_keys_not_loaded_exception_handler)
register_validation_error_handler(app)


def _append_background_task(existing, task: BackgroundTask) -> BackgroundTask:
    """Acrescenta uma tarefa sem descartar a que a resposta ja tiver."""

    if existing is None:
        return task

    if isinstance(existing, BackgroundTasks):
        existing.tasks.append(task)
        return existing

    return BackgroundTasks([existing, task])


@app.middleware("http")
async def remember_client_ip(request: Request, call_next) -> Response:
    """Guarda o IP de origem para os eventos de seguranca da requisicao (ADR-008).

    A origem e resolvida uma vez, atras do gateway so pelo proxy confiavel (SPEC-003, R8),
    e e a mesma usada no limite de requisicoes.
    """

    peer = request.client.host if request.client is not None else None
    origin = resolve_client_ip(
        peer,
        request.headers.get("x-forwarded-for"),
        getattr(request.app.state, "trusted_proxy_networks", ()),
    )
    setattr(request.state, CLIENT_ORIGIN_STATE, origin)
    token = set_client_ip(origin if peer else None)

    try:
        return await call_next(request)
    finally:
        reset_client_ip(token)


@app.middleware("http")
async def record_session_activity(request: Request, call_next) -> Response:
    """Grava a atividade apos resposta autenticada 2xx, em background para nao atrasar a resposta."""

    response = await call_next(request)
    session_id = getattr(request.state, AUTHENTICATED_SESSION_ID_STATE, None)
    recorder = getattr(request.state, AUTHENTICATED_ACTIVITY_RECORDER_STATE, None)

    if session_id is None or recorder is None:
        return response

    if not 200 <= response.status_code < 300:
        return response

    response.background = _append_background_task(
        response.background,
        BackgroundTask(recorder, session_id),
    )

    return response


health_router = APIRouter(route_class=StrictQueryRoute)


@health_router.get("/health", tags=["health"])
def health_check() -> SuccessResponse:
    """Retorna o estado basico do servico para health checks locais."""

    return build_success_response(
        {
            "service": "auth-api",
            "status": "ok",
        }
    )


app.include_router(health_router, prefix=API_V1_PREFIX)
app.include_router(auth_router, prefix=API_V1_PREFIX)
app.include_router(keys_router, prefix=API_V1_PREFIX)
