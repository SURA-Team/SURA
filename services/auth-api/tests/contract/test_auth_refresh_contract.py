from __future__ import annotations

from datetime import timedelta


def test_auth_refresh_valido_retorna_novos_tokens_sem_authorization(auth_http_context) -> None:
    login_data = auth_http_context.login()
    session_expires_at = login_data["SessionExpiresAt"]
    auth_http_context.Clock.CurrentTime += timedelta(minutes=10)

    response = auth_http_context.Client.post(
        "/auth/refresh",
        json={"refreshToken": login_data["refreshToken"]},
    )

    body = response.json()
    data = body["data"]

    assert response.status_code == 200
    assert body["success"] is True
    assert data["accessToken"]
    assert data["refreshToken"]
    assert data["refreshToken"] != login_data["refreshToken"]
    assert data["tokenType"] == "Bearer"
    assert data["expiresIn"] == 900
    assert data["refreshExpiresIn"] == 604800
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
        json={"refreshToken": login_data["refreshToken"]},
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
        json={"refreshToken": login_data["refreshToken"]},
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
        json={"refreshToken": login_data["refreshToken"]},
    )

    assert primeiro_refresh.status_code == 200

    auth_http_context.Clock.CurrentTime += timedelta(minutes=1)
    segundo_refresh = auth_http_context.Client.post(
        "/auth/refresh",
        json={"refreshToken": login_data["refreshToken"]},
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
        json={"refreshToken": login_data["refreshToken"]},
    )
    body = response.json()

    assert response.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_REFRESH_FAILED"


def test_auth_refresh_invalido_retorna_erro_seguro(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        "/auth/refresh",
        json={"refreshToken": "refresh-token-invalido"},
    )
    body = response.json()

    assert response.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_REFRESH_FAILED"


def _post_refresh(auth_http_context, refresh_token: str):
    return auth_http_context.Client.post("/auth/refresh", json={"refreshToken": refresh_token})


def _revoke_device(auth_http_context, device_identifier: str) -> None:
    device = auth_http_context.DeviceRepository.get_by_user_and_identifier(
        auth_http_context.User.user_id,
        device_identifier,
    )
    assert device is not None
    device.revoke(at=auth_http_context.Clock.CurrentTime, reason="teste")
    auth_http_context.DeviceRepository.save(device)


def test_auth_refresh_com_campo_pascal_case_retorna_validacao(auth_http_context) -> None:
    # TASK-AUTH-016 antecipa o camelCase do corpo de renovacao (ADR-010); a falha sai como
    # HTTP 400 (ADR-011).
    login_data = auth_http_context.login()

    response = auth_http_context.Client.post(
        "/auth/refresh",
        json={"RefreshToken": login_data["refreshToken"]},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert login_data["refreshToken"] not in response.text


def test_auth_refresh_mantem_o_dispositivo_no_token_rotacionado(auth_http_context) -> None:
    login_data = auth_http_context.login(device_identifier="aparelho-001")

    response = _post_refresh(auth_http_context, login_data["refreshToken"])

    assert response.status_code == 200
    old_record = auth_http_context.RefreshTokenRepository.find_by_hash(
        auth_http_context.TokenService.hash_refresh_token(login_data["refreshToken"])
    )
    new_record = auth_http_context.RefreshTokenRepository.find_by_hash(
        auth_http_context.TokenService.hash_refresh_token(response.json()["data"]["refreshToken"])
    )
    assert old_record is not None
    assert new_record is not None
    assert new_record.device_id == old_record.device_id
    assert new_record.session_id == old_record.session_id


def test_auth_refresh_de_dispositivo_revogado_retorna_401_e_audita(auth_http_context) -> None:
    # TASK-AUTH-016: dispositivo revogado nao renova (ADR-005).
    login_data = auth_http_context.login(device_identifier="aparelho-001")
    _revoke_device(auth_http_context, "aparelho-001")

    response = _post_refresh(auth_http_context, login_data["refreshToken"])

    body = response.json()
    assert response.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_REFRESH_FAILED"
    denied = [
        event
        for event in auth_http_context.AuditRepository.list_events()
        if event.reason == "device_revoked"
    ]
    assert len(denied) == 1
    assert login_data["refreshToken"] not in repr(denied[0])


def test_auth_refresh_de_outro_dispositivo_segue_apos_revogacao(auth_http_context) -> None:
    revogado = auth_http_context.login(device_identifier="aparelho-001")
    ativo = auth_http_context.login(device_identifier="aparelho-002")
    _revoke_device(auth_http_context, "aparelho-001")

    assert _post_refresh(auth_http_context, revogado["refreshToken"]).status_code == 401
    assert _post_refresh(auth_http_context, ativo["refreshToken"]).status_code == 200


def test_auth_novo_login_com_senha_reativa_dispositivo_revogado(auth_http_context) -> None:
    # ADR-005: a revogacao do dispositivo volta a exigir a senha.
    auth_http_context.login(device_identifier="aparelho-001")
    _revoke_device(auth_http_context, "aparelho-001")

    novo_login = auth_http_context.login(device_identifier="aparelho-001")

    assert _post_refresh(auth_http_context, novo_login["refreshToken"]).status_code == 200
