from __future__ import annotations

import pytest


def test_auth_login_valido_retorna_contrato_pascal_case(auth_http_context) -> None:
    data = auth_http_context.login()

    assert data["AccessToken"]
    assert data["RefreshToken"]
    assert data["TokenType"] == "Bearer"
    assert data["ExpiresIn"] == 900
    assert data["RefreshExpiresIn"] == 86400
    assert data["SessionExpiresAt"]
    assert data["SessionExpiresIn"] == 3600
    assert data["ActivityPromptAfter"] == 2700
    assert data["RequiresActivityConfirmation"] is False
    assert data["User"]["Id"] == auth_http_context.User.user_id
    assert data["User"]["Email"] == auth_http_context.User.email


def test_auth_login_invalido_retorna_erro_seguro(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        "/auth/login",
        json={
            "Email": "nao-existe@example.com",
            "Password": "senha-segura",
        },
    )

    body = response.json()

    assert response.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_LOGIN_FAILED"


def test_auth_login_sem_campos_obrigatorios_retorna_validacao(auth_http_context) -> None:
    response = auth_http_context.Client.post("/auth/login", json={"Email": auth_http_context.User.email})

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"]["field"] == "Password"
    assert "obrigatorio" in response.json()["error"]["message"]


def test_auth_login_rejeita_campo_desconhecido_sem_expor_valor(auth_http_context) -> None:
    secret = "SenhaSecreta@123"
    response = auth_http_context.Client.post(
        "/auth/login",
        json={
            "Email": auth_http_context.User.email,
            "Password": "Senha@123",
            "OutroCampo": secret,
        },
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "desconhecido" in response.json()["error"]["message"]
    assert secret not in response.text
    assert auth_http_context.PasswordService.VerificationCalls == 0


def test_auth_login_aceita_72_bytes_utf8_sem_exigir_composicao(auth_http_context) -> None:
    password = "a" * 68 + "\U0001f98a"
    assert len(password.encode("utf-8")) == 72

    response = auth_http_context.Client.post(
        "/auth/login",
        json={"Email": auth_http_context.User.email, "Password": password},
    )

    assert response.status_code == 200
    assert auth_http_context.PasswordService.VerificationCalls == 1


@pytest.mark.parametrize("password", ["A" * 73, "A" * 69 + "\U0001f98a"])
def test_auth_login_rejeita_73_bytes_sem_verificar_senha(
    auth_http_context, caplog, password: str
) -> None:
    assert len(password.encode("utf-8")) == 73

    response = auth_http_context.Client.post(
        "/auth/login",
        json={"Email": auth_http_context.User.email, "Password": password},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "72 bytes" in response.json()["error"]["message"]
    assert password not in response.text
    assert password not in caplog.text
    assert password not in repr(auth_http_context.AuditRepository.list_events())
    assert auth_http_context.PasswordService.VerificationCalls == 0


def test_auth_routes_estao_registradas_e_health_continua_funcionando(auth_http_context) -> None:
    paths = set(auth_http_context.Client.app.openapi()["paths"])
    health_response = auth_http_context.Client.get("/health")

    assert "/health" in paths
    assert "/auth/login" in paths
    assert "/auth/password/forgot" in paths
    assert "/auth/refresh" in paths
    assert "/auth/me" in paths
    assert "/auth/logout" in paths
    assert "/auth/session/confirm-activity" in paths
    assert health_response.status_code == 200
