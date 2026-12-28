from __future__ import annotations

import pytest


def test_auth_login_valido_retorna_tokens_em_camel_case(auth_http_context) -> None:
    # Tokens em camelCase (TASK-AUTH-016); janela de sessao pelo contrato (TASK-AUTH-015).
    data = auth_http_context.login()

    assert data["accessToken"]
    assert data["refreshToken"]
    assert data["tokenType"] == "Bearer"
    assert data["expiresIn"] == 900
    assert data["refreshExpiresIn"] == 604800
    assert data["sessionInactivityTimeout"] == 1800
    assert data["sessionAbsoluteTimeout"] == 43200
    assert data["user"]["id"] == auth_http_context.User.user_id
    assert data["user"]["email"] == auth_http_context.User.email

    for campo_descontinuado in (
        "SessionExpiresAt",
        "SessionExpiresIn",
        "ActivityPromptAfter",
        "RequiresActivityConfirmation",
    ):
        assert campo_descontinuado not in data


def test_auth_login_invalido_retorna_erro_seguro(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        "/api/v1/auth/login",
        json={
            "email": "nao-existe@example.com",
            "password": "senha-segura",
            "deviceIdentifier": "dispositivo-teste",
        },
    )

    body = response.json()

    assert response.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_LOGIN_FAILED"


def test_auth_login_sem_campos_obrigatorios_retorna_validacao(auth_http_context) -> None:
    response = auth_http_context.Client.post("/api/v1/auth/login", json={"email": auth_http_context.User.email})

    assert response.status_code == 400

    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_auth_login_sem_identificador_de_dispositivo_retorna_validacao(auth_http_context) -> None:
    # TASK-AUTH-016: deviceIdentifier e obrigatorio; a falha e HTTP 400 com VALIDATION_ERROR
    # (ADR-011, TASK-AUTH-025).
    response = auth_http_context.Client.post(
        "/api/v1/auth/login",
        json={"email": auth_http_context.User.email, "password": "senha-segura"},
    )

    assert response.status_code == 400

    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert auth_http_context.PasswordService.VerificationCalls == 0


def test_auth_login_com_campos_pascal_case_retorna_validacao(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        "/api/v1/auth/login",
        json={
            "Email": auth_http_context.User.email,
            "Password": "senha-segura",
            "DeviceIdentifier": "dispositivo-teste",
        },
    )

    assert response.status_code == 400

    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_auth_login_vincula_sessao_e_refresh_token_ao_dispositivo(auth_http_context) -> None:
    # TASK-AUTH-016: o refresh token emitido fica associado a usuario, sessao e dispositivo.
    data = auth_http_context.login(device_identifier="aparelho-aleatorio-001")

    device = auth_http_context.DeviceRepository.get_by_user_and_identifier(
        auth_http_context.User.user_id,
        "aparelho-aleatorio-001",
    )
    refresh_record = auth_http_context.RefreshTokenRepository.find_by_hash(
        auth_http_context.TokenService.hash_refresh_token(data["refreshToken"])
    )

    assert device is not None
    assert refresh_record is not None
    assert refresh_record.user_id == auth_http_context.User.user_id
    assert refresh_record.device_id == device.device_id
    session = auth_http_context.SessionRepository.get_by_id(refresh_record.session_id)
    assert session is not None
    assert session.device_id == device.device_id


def test_auth_login_repetido_no_mesmo_dispositivo_reaproveita_o_registro(auth_http_context) -> None:
    primeiro = auth_http_context.login(device_identifier="aparelho-001")
    segundo = auth_http_context.login(device_identifier="aparelho-001")
    outro = auth_http_context.login(device_identifier="aparelho-002")

    def device_id(data: dict) -> str | None:
        record = auth_http_context.RefreshTokenRepository.find_by_hash(
            auth_http_context.TokenService.hash_refresh_token(data["refreshToken"])
        )
        assert record is not None
        return record.device_id

    assert device_id(primeiro) == device_id(segundo)
    assert device_id(outro) != device_id(primeiro)


def test_auth_routes_estao_registradas_e_health_continua_funcionando(auth_http_context) -> None:
    # Le as rotas pelo schema OpenAPI, que nao depende da estrutura interna de app.routes
    # (a partir do FastAPI 0.14x, routers incluidos aparecem como _IncludedRouter).
    paths = set(auth_http_context.Client.app.openapi()["paths"])
    health_response = auth_http_context.Client.get("/api/v1/health")

    assert "/api/v1/health" in paths
    assert "/api/v1/auth/login" in paths
    assert "/api/v1/auth/password/forgot" in paths
    assert "/api/v1/auth/refresh" in paths
    assert "/api/v1/auth/me" in paths
    assert "/api/v1/auth/logout" in paths
    # A confirmacao de atividade foi descontinuada pela TASK-AUTH-015.
    assert "/api/v1/auth/session/confirm-activity" not in paths
    assert health_response.status_code == 200


def test_auth_login_aceita_72_bytes_utf8_sem_exigir_composicao(auth_http_context) -> None:
    # TASK-AUTH-017: o login so confere o limite de bytes, sem a politica de composicao.
    password = "a" * 68 + "🦊"
    assert len(password.encode("utf-8")) == 72

    response = auth_http_context.Client.post(
        "/api/v1/auth/login",
        json={
            "email": auth_http_context.User.email,
            "password": password,
            "deviceIdentifier": "dispositivo-teste",
        },
    )

    assert response.status_code == 200
    assert auth_http_context.PasswordService.VerificationCalls == 1


@pytest.mark.parametrize(
    "password",
    ["A" * 73, "A" * 69 + "🦊"],
    ids=["um-byte", "multiplos-bytes"],
)
def test_auth_login_rejeita_73_bytes_sem_verificar_senha(
    auth_http_context, caplog, password: str
) -> None:
    # TASK-AUTH-017: acima de 72 bytes, HTTP 400 com a regra, sem chamar o bcrypt (ADR-006).
    assert len(password.encode("utf-8")) == 73

    response = auth_http_context.Client.post(
        "/api/v1/auth/login",
        json={
            "email": auth_http_context.User.email,
            "password": password,
            "deviceIdentifier": "dispositivo-teste",
        },
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": "password"}
    assert "72 bytes" in response.json()["error"]["message"]
    assert password not in response.text
    assert password not in caplog.text
    assert password not in repr(auth_http_context.AuditRepository.list_events())
    assert auth_http_context.PasswordService.VerificationCalls == 0


def test_auth_login_do_reativado_so_aceita_a_temporaria_com_troca_obrigatoria(
    reactivated_http_context,
) -> None:
    """SPEC-016, cenario 1.4: a senha anterior nao entra; a temporaria abre a sessao restrita."""
    old = reactivated_http_context.login(reactivated_http_context.OldPassword)
    temporary = reactivated_http_context.login(reactivated_http_context.TemporaryPassword)

    assert old.status_code == 401
    assert old.json()["error"]["code"] == "AUTH_LOGIN_FAILED"
    assert temporary.status_code == 200
    assert temporary.json()["data"]["passwordChangeRequired"] is True


def test_auth_login_do_reativado_com_temporaria_vencida_tem_codigo_proprio(
    reactivated_http_context,
) -> None:
    """SPEC-016, cenario 1.4: vencida e correta, para orientar a redefinicao de senha."""
    reactivated_http_context.expire_temporary_password()

    response = reactivated_http_context.login(reactivated_http_context.TemporaryPassword)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_TEMPORARY_PASSWORD_EXPIRED"
