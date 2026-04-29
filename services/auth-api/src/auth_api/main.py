"""Ponto de entrada HTTP do auth-api."""

from __future__ import annotations

from fastapi import FastAPI
from sura_common.responses import SuccessResponse, build_success_response

app = FastAPI(title="S.U.R.A. Auth API", version="0.0.1")


@app.get("/health", tags=["health"])
def health_check() -> SuccessResponse:
    """Retorna o estado basico do servico para health checks locais."""

    return build_success_response(
        {
            "service": "auth-api",
            "status": "ok",
        }
    )
