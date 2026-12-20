"""Ponto de entrada HTTP do files-api (Servico de Arquivos)."""

from __future__ import annotations

from fastapi import FastAPI
from sura_common.responses import SuccessResponse, build_success_response

from files_api.api.errors import register_error_handlers
from files_api.api.routes import files_router, folders_router

app = FastAPI(title="S.U.R.A. Arquivos API", version="0.0.1")
register_error_handlers(app)
app.include_router(files_router)
app.include_router(folders_router)


@app.get("/health", tags=["health"])
def health_check() -> SuccessResponse:
    """Retorna o estado basico do servico para health checks locais."""

    return build_success_response(
        {
            "service": "files-api",
            "status": "ok",
        }
    )
