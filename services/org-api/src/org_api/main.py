"""Ponto de entrada HTTP do org-api (Estrutura Organizacional)."""

from __future__ import annotations

from fastapi import FastAPI
from sura_common.responses import SuccessResponse, build_success_response

app = FastAPI(title="S.U.R.A. Estrutura Organizacional API", version="0.0.1")


@app.get("/health", tags=["health"])
def health_check() -> SuccessResponse:
    """Retorna o estado basico do servico para health checks locais."""

    return build_success_response(
        {
            "service": "org-api",
            "status": "ok",
        }
    )
