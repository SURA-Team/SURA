"""Ponto de entrada HTTP do tasks-api (Gerenciamento de Tarefas, SPEC-035).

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

from tasks_api.api.dependencies import get_correlation_id
from tasks_api.api.errors import register_error_handlers
from tasks_api.api.routes import search, task_summary, tasks, team

# Prefixo das rotas do contrato (`servers: /api/v1`, ADR-012).
API_PREFIX = tasks.API_PREFIX


def create_app() -> FastAPI:
    """Monta o app com os tratadores de erro, a correlacao e o health check."""

    # O log de acesso nao grava os valores da query string (busca por nome, por exemplo).
    install_access_log_filter()

    application = FastAPI(title="S.U.R.A. Tasks API", version="0.0.1")
    register_error_handlers(application)
    # O painel antes: `/tasks/team` nao pode cair em `/tasks/{taskId}` (SPEC-038).
    application.include_router(team.router)
    # A busca antes: `/tasks/search` nao pode cair em `/tasks/{taskId}` (SPEC-039).
    application.include_router(search.router)
    application.include_router(tasks.router)
    # SPEC-030: operacao interna, so para o Chat.
    application.include_router(task_summary.router)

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

        return build_success_response({"service": "tasks-api", "status": "ok"})

    return application


app = create_app()
