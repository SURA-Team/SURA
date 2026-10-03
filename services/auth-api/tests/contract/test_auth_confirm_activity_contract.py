"""A confirmacao explicita de atividade foi descontinuada (TASK-AUTH-015, ADR-005).

O arquivo mantem o nome porque e aqui que se documenta o destino da rota: ela
deixou de existir e o 404 vem do proprio roteamento do FastAPI, nao de um handler
que devolve 404.
"""

from __future__ import annotations

import pytest

pytest.importorskip("fastapi.testclient")

from auth_api.main import app

CAMINHO_DESCONTINUADO = "/auth/session/confirm-activity"


def test_auth_session_confirm_activity_nao_existe_mais(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        CAMINHO_DESCONTINUADO,
        json={"RefreshToken": "qualquer-valor"},
    )

    assert response.status_code == 404


def test_auth_session_confirm_activity_tambem_responde_404_sem_corpo(auth_http_context) -> None:
    assert auth_http_context.Client.post(CAMINHO_DESCONTINUADO).status_code == 404


def test_nenhuma_rota_registrada_corresponde_a_confirmacao_de_atividade() -> None:
    # Garante que o 404 vem da ausencia da rota, e nao de um handler escondido.
    caminhos = {getattr(rota, "path", None) for rota in app.routes}

    assert CAMINHO_DESCONTINUADO not in caminhos
    assert not any(
        caminho is not None and "confirm-activity" in caminho for caminho in caminhos
    )
