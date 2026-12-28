"""Ponto de entrada HTTP do notifications-api (Notificacoes do SURA, SPEC-040).

Os logs da aplicacao saem em JSON, uma linha por registro, com o identificador de
correlacao recebido em `X-Correlation-ID` (ou gerado), que tambem segue para as
dependencias e volta na resposta (constituicao, principio V).
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from sura_common.logging import install_access_log_filter
from sura_common.responses import SuccessResponse, build_success_response
from sura_common.tracing import CORRELATION_ID_HEADER

from notifications_api.api.dependencies import get_correlation_id
from notifications_api.api.errors import register_error_handlers
from notifications_api.api.routes import center, events, push_devices
from notifications_api.api.routes.common import API_PREFIX

__all__ = ["API_PREFIX", "app", "create_app"]


def create_app() -> FastAPI:
    """Monta o app com os tratadores de erro, a correlacao e o health check."""

    # O log de acesso nao grava os valores da query string (o cursor, por exemplo).
    install_access_log_filter()

    application = FastAPI(title="S.U.R.A. Notifications API", version="0.0.1")
    register_error_handlers(application)
    application.include_router(center.router)
    application.include_router(push_devices.router)
    application.include_router(events.router)

    @application.middleware("http")
    async def propagate_correlation_id(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        """Decide o identificador de correlacao da requisicao e o devolve na resposta."""

        correlation_id = get_correlation_id(request)
        response = await call_next(request)
        response.headers[CORRELATION_ID_HEADER] = correlation_id
        return response

    @application.get("/health", tags=["health"])
    def health_check() -> SuccessResponse:
        """Retorna o estado basico do servico para health checks locais."""

        return build_success_response({"service": "notifications-api", "status": "ok"})

    return application


app = create_app()
