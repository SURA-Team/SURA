"""Ponto de entrada HTTP do auth-api."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sura_common.responses import (
    SuccessResponse,
    build_error_response,
    build_success_response,
)

from auth_api.api.dependencies import (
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
    request, exc: RequestValidationError
) -> JSONResponse:
    """Devolve erros de senha seguros no contrato de validacao da Auth API."""

    if request.url.path not in {"/auth/login", "/auth/password/reset"}:
        from fastapi.exception_handlers import request_validation_exception_handler

        return await request_validation_exception_handler(request, exc)

    message = "Corpo da requisicao invalido."
    for error in exc.errors():
        if error["type"] in {"password_too_long", "password_policy"}:
            message = error["msg"]
            break

    return JSONResponse(
        status_code=400,
        content=build_error_response(code="VALIDATION_ERROR", message=message),
    )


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
