"""Ponto de entrada HTTP do auth-api."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.background import BackgroundTask, BackgroundTasks
from starlette.responses import Response
from sura_common.responses import (
    SuccessResponse,
    build_error_response,
    build_success_response,
)

from auth_api.api.dependencies import (
    AUTHENTICATED_ACTIVITY_RECORDER_STATE,
    AUTHENTICATED_SESSION_ID_STATE,
    AuthenticationRequiredError,
    authentication_required_exception_handler,
)
from auth_api.api.routes import auth_router
from auth_api.settings import load_auth_settings

settings = load_auth_settings()
app = FastAPI(title="S.U.R.A. Auth API", version="0.0.1")
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_allowed_origins),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
app.add_exception_handler(AuthenticationRequiredError, authentication_required_exception_handler)


@app.exception_handler(RequestValidationError)
async def auth_validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Converte validacao de toda a Auth API em HTTP 400 sem ecoar entradas."""

    error = exc.errors()[0]
    location = error.get("loc", ())
    field = location[-1] if location else None
    # login e refresh ja usam camelCase (TASK-AUTH-016); as demais rotas seguem em PascalCase.
    known_fields = {
        "email",
        "password",
        "deviceIdentifier",
        "refreshToken",
        "Email",
        "ResetToken",
        "NewPassword",
        "RefreshToken",
    }
    details = {"field": field} if field in known_fields else None
    error_type = error["type"]

    if error_type == "extra_forbidden":
        message = "O corpo contem um campo desconhecido."
    elif error_type in {"password_too_long", "string_too_long"} and field in {
        "password",
        "NewPassword",
    }:
        message = f"{field}: a senha deve ter no maximo 72 bytes em UTF-8."
    elif error_type == "password_policy":
        message = f"NewPassword: {error['msg']}"
    elif error_type == "string_too_short" and field == "NewPassword":
        message = "NewPassword: a senha deve ter pelo menos 8 caracteres."
    elif error_type == "string_too_short" and field == "password":
        message = "password: a senha e obrigatoria."
    elif error_type == "string_too_long" and field == "ResetToken":
        message = "ResetToken: excede o tamanho permitido."
    elif error_type == "missing" and field in known_fields:
        message = f"{field}: campo obrigatorio."
    elif error_type == "value_error" and field == "Email":
        message = "Email: formato invalido."
    elif field in known_fields:
        message = f"{field}: valor invalido."
    else:
        message = "Corpo da requisicao invalido."

    return JSONResponse(
        status_code=400,
        content=build_error_response(
            code="VALIDATION_ERROR", message=message, details=details
        ),
    )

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
