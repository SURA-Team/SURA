"""Ponto de entrada HTTP do users-api (Servico de Usuarios)."""

from __future__ import annotations

from fastapi import FastAPI
from sura_common.responses import SuccessResponse, build_success_response

from users_api.api.errors import register_error_handlers
from users_api.api.reactivation import reactivation_router
from users_api.api.routes import (
    catalog_router,
    job_title_roles_router,
    permissions_router,
    roles_router,
    router,
)
from users_api.api.self_registration import (
    register_self_registration_error_handlers,
    self_registration_router,
)
from users_api.api.structure_options import structure_options_router
from users_api.api.transfer import register_transfer_error_handlers, transfer_router
from users_api.infrastructure.access_log import install_access_log_filter

install_access_log_filter()
app = FastAPI(title="S.U.R.A. Usuarios API", version="0.0.1")
register_error_handlers(app)
register_self_registration_error_handlers(app)
# Antes de `router`, para `/users/me` nao cair em `getUser` (`/users/{id}`).
app.include_router(self_registration_router)
# Antes de `router`: `GET /users/{id}` capturaria `filter-options` e `invitation-options`.
app.include_router(structure_options_router)
app.include_router(router)
app.include_router(catalog_router)
app.include_router(job_title_roles_router)
app.include_router(roles_router)
app.include_router(permissions_router)
register_transfer_error_handlers(app)
app.include_router(transfer_router)
app.include_router(reactivation_router)


@app.get("/health", tags=["health"])
def health_check() -> SuccessResponse:
    """Retorna o estado basico do servico para health checks locais."""

    return build_success_response(
        {
            "service": "users-api",
            "status": "ok",
        }
    )
