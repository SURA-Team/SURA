"""A rota de confirmacao explicita de atividade foi descontinuada."""

from __future__ import annotations

import pytest

pytest.importorskip("fastapi.testclient")

CAMINHO_DESCONTINUADO = "/api/v1/auth/session/confirm-activity"


def test_auth_session_confirm_activity_nao_existe_mais(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        CAMINHO_DESCONTINUADO,
        json={"RefreshToken": "qualquer-valor"},
    )

    assert response.status_code == 404
