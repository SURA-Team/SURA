"""Gravacao da ultima atividade depois da resposta (TASK-AUTH-015).

Cobre o que os testes de `/auth/me` nao conseguem provar sozinhos: que a escrita
acontece **depois** do handler e do envio do corpo, e que ela nao ocorre quando a
requisicao autenticada termina em 4xx, em 5xx ou em excecao.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import timedelta
from typing import Annotated

import pytest

pytest.importorskip("fastapi.testclient")

from fastapi import Depends, HTTPException
from fastapi.testclient import TestClient
from starlette.background import BackgroundTask, BackgroundTasks

from auth_api.api.dependencies import get_current_auth_context
from auth_api.application.auth_service import AuthenticatedContext
from auth_api.main import _compor_background, app

ROTA_SUCESSO = "/testes/atividade/sucesso"
ROTA_QUATRO_XX = "/testes/atividade/conflito"
ROTA_CINCO_XX = "/testes/atividade/erro-interno"


@pytest.fixture
def rotas_de_apoio(auth_http_context) -> Iterator[dict[str, list]]:
    """Registra rotas autenticadas temporarias no app real, com o middleware ativo."""

    observacoes: dict[str, list] = {"atividade_durante_o_handler": []}
    rotas_originais = list(app.router.routes)

    @app.get(ROTA_SUCESSO)
    def _sucesso(
        auth_context: Annotated[AuthenticatedContext, Depends(get_current_auth_context)],
    ) -> dict[str, str]:
        sessao = auth_http_context.SessionRepository.get_by_id(auth_context.session_id)
        observacoes["atividade_durante_o_handler"].append(sessao.last_activity_at)

        return {"ok": "sim"}

    @app.get(ROTA_QUATRO_XX)
    def _conflito(
        auth_context: Annotated[AuthenticatedContext, Depends(get_current_auth_context)],
    ) -> dict[str, str]:
        del auth_context

        raise HTTPException(status_code=409, detail="conflito simulado")

    @app.get(ROTA_CINCO_XX)
    def _erro_interno(
        auth_context: Annotated[AuthenticatedContext, Depends(get_current_auth_context)],
    ) -> dict[str, str]:
        del auth_context

        raise RuntimeError("falha simulada depois de autenticar")

    try:
        yield observacoes
    finally:
        app.router.routes = rotas_originais


def _bearer(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


def _session_id(auth_http_context, access_token: str) -> str:
    payload = auth_http_context.TokenService.validate_access_token(
        access_token,
        current_time=auth_http_context.Clock.CurrentTime,
    )

    assert payload is not None

    return payload["session_id"]


def test_ComporBackgroundPreservaTarefaJaExistenteNaResposta() -> None:
    executadas: list[str] = []
    existente = BackgroundTask(executadas.append, "existente")
    nova = BackgroundTask(executadas.append, "nova")

    composta = _compor_background(existente, nova)

    assert isinstance(composta, BackgroundTasks)
    assert composta.tasks == [existente, nova]
    # Sem tarefa previa, a nova e usada diretamente.
    assert _compor_background(None, nova) is nova
    # Com um conjunto previo, a nova e acrescentada ao fim, sem substituir.
    conjunto = BackgroundTasks([existente])

    assert _compor_background(conjunto, nova) is conjunto
    assert conjunto.tasks == [existente, nova]


def test_AtividadeEGravadaSomenteDepoisDeOHandlerTerminar(
    auth_http_context,
    rotas_de_apoio,
) -> None:
    login_data = auth_http_context.login()
    session_id = _session_id(auth_http_context, login_data["accessToken"])
    atividade_do_login = auth_http_context.SessionRepository.get_by_id(session_id).last_activity_at
    auth_http_context.Clock.CurrentTime += timedelta(minutes=5)

    response = auth_http_context.Client.get(
        ROTA_SUCESSO,
        headers=_bearer(login_data["accessToken"]),
    )
    atividade_final = auth_http_context.SessionRepository.get_by_id(session_id).last_activity_at

    assert response.status_code == 200
    # Durante o handler a atividade ainda era a do login: a escrita nao acontece na
    # autenticacao nem antes de o handler terminar.
    assert rotas_de_apoio["atividade_durante_o_handler"] == [atividade_do_login]
    # Depois da resposta, o background ja rodou e gravou o instante atual.
    assert atividade_final == auth_http_context.Clock.CurrentTime


def test_FalhaAoGravarAtividadeNoBackgroundNaoAfetaARespostaBemSucedida(
    auth_http_context,
    rotas_de_apoio,
) -> None:
    del rotas_de_apoio
    login_data = auth_http_context.login()
    session_id = _session_id(auth_http_context, login_data["accessToken"])
    sessao_antes = auth_http_context.SessionRepository.get_by_id(session_id)
    auth_http_context.Clock.CurrentTime += timedelta(minutes=5)
    chamadas: list[str] = []

    def update_last_activity_que_falha(session_id_recebido: str, at) -> bool:
        del at

        chamadas.append(session_id_recebido)

        raise RuntimeError("falha simulada de persistencia da atividade")

    auth_http_context.SessionRepository.update_last_activity = update_last_activity_que_falha

    # A chamada nao pode levantar: o background roda depois do envio do corpo.
    response = auth_http_context.Client.get(
        "/auth/me",
        headers=_bearer(login_data["accessToken"]),
    )
    body = response.json()

    assert response.status_code == 200
    assert body["success"] is True
    assert body["data"]["Session"]["SessionId"] == session_id
    assert body["data"]["Session"]["sessionInactivityTimeout"] == 1800
    assert body["data"]["Session"]["sessionAbsoluteTimeout"] == 43200
    # Exatamente uma tentativa, sem retry sincrono nem segunda escrita.
    assert chamadas == [session_id]

    sessao_depois = auth_http_context.SessionRepository.get_by_id(session_id)

    assert sessao_depois.status == sessao_antes.status
    assert sessao_depois.last_activity_at == sessao_antes.last_activity_at


def test_RequisicaoAutenticadaQueTerminaEm4xxNaoRenovaAtividade(
    auth_http_context,
    rotas_de_apoio,
) -> None:
    del rotas_de_apoio
    login_data = auth_http_context.login()
    session_id = _session_id(auth_http_context, login_data["accessToken"])
    atividade_antes = auth_http_context.SessionRepository.get_by_id(session_id).last_activity_at
    auth_http_context.Clock.CurrentTime += timedelta(minutes=5)

    response = auth_http_context.Client.get(
        ROTA_QUATRO_XX,
        headers=_bearer(login_data["accessToken"]),
    )

    # A autenticacao ocorreu (nao e 401); a falha veio depois, no handler.
    assert response.status_code == 409
    assert (
        auth_http_context.SessionRepository.get_by_id(session_id).last_activity_at
        == atividade_antes
    )


def test_RequisicaoAutenticadaQueTerminaEm5xxNaoRenovaAtividade(
    auth_http_context,
    rotas_de_apoio,
) -> None:
    del rotas_de_apoio
    login_data = auth_http_context.login()
    session_id = _session_id(auth_http_context, login_data["accessToken"])
    atividade_antes = auth_http_context.SessionRepository.get_by_id(session_id).last_activity_at
    auth_http_context.Clock.CurrentTime += timedelta(minutes=5)

    # O cliente padrao propaga a excecao do servidor; aqui observamos o 500 real,
    # sem mascarar a excecao em producao.
    cliente_tolerante = TestClient(app, raise_server_exceptions=False)
    response = cliente_tolerante.get(
        ROTA_CINCO_XX,
        headers=_bearer(login_data["accessToken"]),
    )

    assert response.status_code == 500
    assert (
        auth_http_context.SessionRepository.get_by_id(session_id).last_activity_at
        == atividade_antes
    )


def test_ExcecaoAntesDeProduzirRespostaNaoAgendaAtividade(
    auth_http_context,
    rotas_de_apoio,
) -> None:
    del rotas_de_apoio
    login_data = auth_http_context.login()
    session_id = _session_id(auth_http_context, login_data["accessToken"])
    atividade_antes = auth_http_context.SessionRepository.get_by_id(session_id).last_activity_at
    auth_http_context.Clock.CurrentTime += timedelta(minutes=5)

    # Sem `raise_server_exceptions=False`, a excecao sobe e nenhuma Response e
    # produzida: o middleware nao chega a agendar nada.
    with pytest.raises(RuntimeError):
        auth_http_context.Client.get(
            ROTA_CINCO_XX,
            headers=_bearer(login_data["accessToken"]),
        )

    assert (
        auth_http_context.SessionRepository.get_by_id(session_id).last_activity_at
        == atividade_antes
    )
