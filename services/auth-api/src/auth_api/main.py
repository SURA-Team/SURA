"""Ponto de entrada HTTP do auth-api."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.background import BackgroundTask, BackgroundTasks
from starlette.responses import Response
from sura_common.responses import SuccessResponse, build_success_response

from auth_api.api.dependencies import (
    AUTHENTICATED_ACTIVITY_RECORDER_STATE,
    AUTHENTICATED_SESSION_ID_STATE,
    AuthenticationRequiredError,
    authentication_required_exception_handler,
)
from auth_api.api.routes import auth_router
from auth_api.api.validation import StrictQueryRoute, register_validation_error_handler
from auth_api.settings import load_auth_settings

settings = load_auth_settings()
app = FastAPI(title="S.U.R.A. Auth API", version="0.0.1")
# Rotas declaradas direto no app tambem recusam parametros de consulta desconhecidos (ADR-011).
app.router.route_class = StrictQueryRoute
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_allowed_origins),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
app.add_exception_handler(AuthenticationRequiredError, authentication_required_exception_handler)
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


app.include_router(auth_router)


@app.get("/health", tags=["health"])
def health_check() -> SuccessResponse:
    """Retorna o estado basico do servico para health checks locais."""

    return build_success_response(
        {
            "service": "auth-api",
            "status": "ok",
        }
    )
