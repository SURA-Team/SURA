"""Ponto de entrada HTTP do org-api (Estrutura Organizacional)."""

from __future__ import annotations

from fastapi import FastAPI
from sura_common.logging import install_access_log_filter
from sura_common.responses import SuccessResponse, build_success_response

from org_api.api.errors import register_error_handlers
from org_api.api.routes import (
    job_titles_router,
    managed_units_router,
    organizational_managers_router,
    properties_router,
    property_directory_router,
    property_manager_changes_router,
    property_types_router,
    sectors_router,
    structure_tree_router,
    unit_managers_router,
)

# O log de acesso nao grava os valores da query string: `query` de `listPropertyManagers`
# pode ser nome ou e-mail (contrato de Usuarios, `listPropertyManagerCandidates`).
install_access_log_filter()

app = FastAPI(title="S.U.R.A. Estrutura Organizacional API", version="0.0.1")
register_error_handlers(app)
# `/properties/directory` vem antes de `/properties/{property_id}` (SPEC-002).
app.include_router(property_directory_router)
app.include_router(properties_router)
app.include_router(job_titles_router)
app.include_router(sectors_router)
app.include_router(property_types_router)
app.include_router(organizational_managers_router)
# Rotas internas, so para o Servico de Usuarios (SPEC-013, ADR-031).
app.include_router(property_manager_changes_router)
# Estrutura ativa, so para o Servico de Usuarios (SPEC-019, ADR-031).
app.include_router(structure_tree_router)
# Rota interna, so para o Servico de Arquivos (SPEC-002, ADR-054).
app.include_router(managed_units_router)
app.include_router(unit_managers_router)


@app.get("/health", tags=["health"])
def health_check() -> SuccessResponse:
    """Retorna o estado basico do servico para health checks locais."""

    return build_success_response(
        {
            "service": "org-api",
            "status": "ok",
        }
    )
