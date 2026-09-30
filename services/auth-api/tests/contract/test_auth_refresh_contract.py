from __future__ import annotations

from datetime import timedelta


def test_auth_refresh_valido_retorna_novos_tokens_sem_authorization(auth_http_context) -> None:
    login_data = auth_http_context.login()
    session_expires_at = login_data["SessionExpiresAt"]
    auth_http_context.Clock.CurrentTime += timedelta(minutes=10)

    response = auth_http_context.Client.post(
        "/auth/refresh",
        json={"RefreshToken": login_data["RefreshToken"]},
    )

    body = response.json()
    data = body["data"]

    assert response.status_code == 200
    assert body["success"] is True
    assert data["AccessToken"]
    assert data["RefreshToken"]
    assert data["RefreshToken"] != login_data["RefreshToken"]
    assert data["TokenType"] == "Bearer"
    assert data["ExpiresIn"] == 900
    assert data["RefreshExpiresIn"] == 604800
    assert data["SessionExpiresAt"] == session_expires_at
    assert data["SessionExpiresIn"] == 3000
    assert data["ActivityPromptAfter"] == 2700
    assert data["RequiresActivityConfirmation"] is False


def test_auth_refresh_nao_estende_sessao(auth_http_context) -> None:
    login_data = auth_http_context.login()
    session_expires_at = login_data["SessionExpiresAt"]
    auth_http_context.Clock.CurrentTime += timedelta(minutes=20)

    response = auth_http_context.Client.post(
        "/auth/refresh",
        json={"RefreshToken": login_data["RefreshToken"]},
    )

    data = response.json()["data"]

    assert response.status_code == 200
    assert data["SessionExpiresAt"] == session_expires_at
    assert data["SessionExpiresIn"] == 2400


def test_auth_refresh_retorna_confirmacao_requerida_na_janela_final(auth_http_context) -> None:
    login_data = auth_http_context.login()
    auth_http_context.Clock.CurrentTime += timedelta(minutes=50)

    response = auth_http_context.Client.post(
        "/auth/refresh",
        json={"RefreshToken": login_data["RefreshToken"]},
    )

    data = response.json()["data"]

    assert response.status_code == 200
    assert data["SessionExpiresIn"] == 600
    assert data["RequiresActivityConfirmation"] is True


def test_auth_refresh_token_antigo_rotacionado_retorna_erro_seguro(auth_http_context) -> None:
    login_data = auth_http_context.login()
    auth_http_context.Clock.CurrentTime += timedelta(minutes=10)
    primeiro_refresh = auth_http_context.Client.post(
        "/auth/refresh",
        json={"RefreshToken": login_data["RefreshToken"]},
    )

    assert primeiro_refresh.status_code == 200

    auth_http_context.Clock.CurrentTime += timedelta(minutes=1)
    segundo_refresh = auth_http_context.Client.post(
        "/auth/refresh",
        json={"RefreshToken": login_data["RefreshToken"]},
    )
    body = segundo_refresh.json()

    assert segundo_refresh.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_REFRESH_FAILED"


def test_auth_refresh_com_sessao_expirada_retorna_erro_seguro(auth_http_context) -> None:
    login_data = auth_http_context.login()
    auth_http_context.Clock.CurrentTime += timedelta(seconds=3601)

    response = auth_http_context.Client.post(
        "/auth/refresh",
        json={"RefreshToken": login_data["RefreshToken"]},
    )
    body = response.json()

    assert response.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_REFRESH_FAILED"


def test_auth_refresh_invalido_retorna_erro_seguro(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        "/auth/refresh",
        json={"RefreshToken": "refresh-token-invalido"},
    )
    body = response.json()

    assert response.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_REFRESH_FAILED"
