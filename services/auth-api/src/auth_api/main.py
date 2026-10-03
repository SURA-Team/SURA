"""Ponto de entrada HTTP do auth-api."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.background import BackgroundTask, BackgroundTasks
from starlette.responses import Response
from sura_common.responses import SuccessResponse, build_success_response

from auth_api.api.dependencies import (
    AUTHENTICATED_ACTIVITY_RECORDER_STATE,
    AUTHENTICATED_SESSION_ID_STATE,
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


def _compor_background(existente, nova: BackgroundTask) -> BackgroundTask:
    """Acrescenta uma tarefa sem descartar a que a resposta ja tiver."""

    if existente is None:
        return nova

    if isinstance(existente, BackgroundTasks):
        existente.tasks.append(nova)
        return existente

    return BackgroundTasks([existente, nova])


@app.middleware("http")
async def registrar_atividade_da_sessao(request: Request, call_next) -> Response:
    """Grava a ultima atividade apos uma requisicao autenticada bem-sucedida.

    TASK-AUTH-015: a sessao e deslizante e renovada pelo uso. A gravacao acontece
    aqui, e nao na dependencia de autenticacao, por dois motivos: so depois do
    handler se sabe se a requisicao terminou com sucesso, e a escrita nao pode
    atrasar o envio da resposta. Por isso ela e anexada em `response.background`,
    que o Starlette executa depois de enviar o corpo.

    Se `call_next` levantar excecao, nao ha resposta e nada e agendado. A
    monotonicidade e o filtro de sessao ativa ficam no repositorio.
    """

    response = await call_next(request)
    session_id = getattr(request.state, AUTHENTICATED_SESSION_ID_STATE, None)
    recorder = getattr(request.state, AUTHENTICATED_ACTIVITY_RECORDER_STATE, None)

    if session_id is None or recorder is None:
        return response

    if not 200 <= response.status_code < 400:
        return response

    response.background = _compor_background(
        response.background,
        BackgroundTask(recorder, session_id),
    )

    return response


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
