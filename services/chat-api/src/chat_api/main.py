"""Ponto de entrada HTTP do chat-api (Servico de Chat, SPEC-022).

Os logs da aplicacao saem em JSON, uma linha por registro, com o identificador de
correlacao recebido em `X-Correlation-ID` (ou gerado), que tambem segue para as
dependencias e volta na resposta (constituicao, principio V).

O `lifespan` monta o tempo real da instancia (SPEC-024): o registro das conexoes, a
escuta `LISTEN chat_realtime` e a verificacao das conexoes vencidas. Sem `DATABASE_URL`,
o tempo real nao sobe, e a conexao WebSocket e recusada com 503.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from sura_common.logging import install_access_log_filter
from sura_common.responses import SuccessResponse, build_success_response
from sura_common.tracing import CORRELATION_ID_HEADER

from chat_api.api.dependencies import (
    get_chat_settings,
    get_correlation_id,
    get_profile_resolver,
    get_session_factory,
)
from chat_api.api.errors import register_error_handlers
from chat_api.api.realtime_runtime import RealtimeRuntime, build_realtime_runtime
from chat_api.api.routes import (
    conversation_requests,
    conversations,
    directory,
    internal,
    link_previews,
    messages,
    notifications,
    participants,
    reactions,
    realtime,
    saved_messages,
    search,
    task_notices,
    threads,
)
from chat_api.infrastructure.link_preview.link_preview_log import (
    silence_http_client_logs,
)
from chat_api.infrastructure.realtime.realtime_log import install_websocket_log_filter

RealtimeFactory = Callable[[], RealtimeRuntime | None]


def default_realtime_runtime() -> RealtimeRuntime | None:
    settings = get_chat_settings()
    if not settings.database_url:
        return None
    return build_realtime_runtime(settings, get_session_factory(), get_profile_resolver())


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    factory: RealtimeFactory = application.state.realtime_factory
    runtime = factory()
    application.state.realtime = runtime
    if runtime is not None:
        await runtime.start()
    try:
        yield
    finally:
        if runtime is not None:
            await runtime.stop()
        application.state.realtime = None


def create_app(realtime_factory: RealtimeFactory = default_realtime_runtime) -> FastAPI:
    """Monta o app com os tratadores de erro, a correlacao e o health check."""

    # O log de acesso nao grava os valores da query string: `search` do diretorio e um
    # nome, e `ticket` da conexao em tempo real nunca vai a log.
    install_access_log_filter()
    install_websocket_log_filter()
    # O endereco pedido na previa de link nunca vai a log, nem com o raiz em INFO.
    silence_http_client_logs()

    application = FastAPI(title="S.U.R.A. Chat API", version="0.0.1", lifespan=lifespan)
    application.state.realtime_factory = realtime_factory
    application.state.realtime = None
    register_error_handlers(application)
    application.include_router(conversations.router)
    application.include_router(conversation_requests.router)
    application.include_router(participants.router)
    application.include_router(messages.router)
    application.include_router(link_previews.router)
    application.include_router(realtime.router)
    application.include_router(directory.router)
    application.include_router(internal.router)
    application.include_router(saved_messages.router)
    # SPEC-030: reacoes.
    application.include_router(reactions.router)
    application.include_router(threads.router)
    application.include_router(task_notices.router)
    # SPEC-033: busca no historico.
    application.include_router(search.router)
    # SPEC-028: total de nao lidas e silencio das conversas.
    application.include_router(notifications.router)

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

        return build_success_response({"service": "chat-api", "status": "ok"})

    return application


app = create_app()
