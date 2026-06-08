"""Ponto de entrada HTTP do auth-api."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sura_common.responses import SuccessResponse, build_success_response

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
