from __future__ import annotations

from datetime import timedelta

from fastapi.testclient import TestClient

from auth_api.domain.session import SessionStatus
from auth_api.main import app


def _session_id_do_access_token(auth_http_context, access_token: str) -> str:
    payload = auth_http_context.TokenService.validate_access_token(
        access_token,
        current_time=auth_http_context.Clock.CurrentTime,
    )

    assert payload is not None

    return payload["session_id"]


def test_auth_refresh_valido_retorna_novos_tokens_sem_authorization(auth_http_context) -> None:
    login_data = auth_http_context.login()
    auth_http_context.Clock.CurrentTime += timedelta(minutes=10)

    response = auth_http_context.Client.post(
        "/api/v1/auth/refresh",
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
    assert data["sessionInactivityTimeout"] == 1800
    assert data["sessionAbsoluteTimeout"] == 43200

    for campo_descontinuado in (
        "SessionExpiresAt",
        "SessionExpiresIn",
        "ActivityPromptAfter",
        "RequiresActivityConfirmation",
    ):
        assert campo_descontinuado not in data


def test_auth_refresh_de_sessao_ativa_nao_desloca_o_teto_e_renova_a_inatividade(
    auth_http_context,
) -> None:
    login_data = auth_http_context.login()
    session_id = _session_id_do_access_token(auth_http_context, login_data["accessToken"])
    sessao_antes = auth_http_context.SessionRepository.get_by_id(session_id)
    auth_http_context.Clock.CurrentTime += timedelta(minutes=20)

    response = auth_http_context.Client.post(
        "/api/v1/auth/refresh",
        json={"refreshToken": login_data["refreshToken"]},
    )

    sessao_depois = auth_http_context.SessionRepository.get_by_id(session_id)

    assert response.status_code == 200
    assert _session_id_do_access_token(
        auth_http_context,
        response.json()["data"]["accessToken"],
    ) == session_id
    assert sessao_depois.started_at == sessao_antes.started_at
    assert sessao_depois.expires_at == sessao_antes.expires_at
    assert sessao_depois.last_activity_at == auth_http_context.Clock.CurrentTime


def test_auth_refresh_com_falha_de_infraestrutura_retorna_500_e_preserva_o_refresh_token(
    auth_http_context,
    monkeypatch,
) -> None:
    login_data = auth_http_context.login()
    auth_http_context.Clock.CurrentTime += timedelta(minutes=10)

    def banco_indisponivel(*args, **kwargs):
        raise RuntimeError("banco indisponivel")

    monkeypatch.setattr(auth_http_context.RefreshTokenRepository, "rotate_active_by_hash", banco_indisponivel)
    response = TestClient(app, raise_server_exceptions=False).post(
        "/api/v1/auth/refresh",
        json={"refreshToken": login_data["refreshToken"]},
    )

    # Indisponibilidade nao e falha de autenticacao: o cliente nao e mandado para o login.
    assert response.status_code == 500
    assert "AUTH_REFRESH_FAILED" not in response.text

    monkeypatch.undo()
    repeticao = auth_http_context.Client.post(
        "/api/v1/auth/refresh",
        json={"refreshToken": login_data["refreshToken"]},
    )

    assert repeticao.status_code == 200


def test_auth_refresh_token_antigo_rotacionado_retorna_erro_seguro(auth_http_context) -> None:
    login_data = auth_http_context.login()
    auth_http_context.Clock.CurrentTime += timedelta(minutes=10)
    primeiro_refresh = auth_http_context.Client.post(
        "/api/v1/auth/refresh",
        json={"refreshToken": login_data["refreshToken"]},
    )

    assert primeiro_refresh.status_code == 200

    auth_http_context.Clock.CurrentTime += timedelta(minutes=1)
    segundo_refresh = auth_http_context.Client.post(
        "/api/v1/auth/refresh",
        json={"refreshToken": login_data["refreshToken"]},
    )
    body = segundo_refresh.json()

    assert segundo_refresh.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_REFRESH_FAILED"


def test_auth_refresh_sobre_sessao_encerrada_cria_nova_sessao(auth_http_context) -> None:
    # TASK-AUTH-015, criterio 6, no nivel HTTP.
    login_data = auth_http_context.login()
    sessao_antiga_id = _session_id_do_access_token(auth_http_context, login_data["accessToken"])
    auth_http_context.Clock.CurrentTime += timedelta(seconds=1800)

    response = auth_http_context.Client.post(
        "/api/v1/auth/refresh",
        json={"refreshToken": login_data["refreshToken"]},
    )
    data = response.json()["data"]
    sessao_nova_id = _session_id_do_access_token(auth_http_context, data["accessToken"])

    assert response.status_code == 200
    assert data["accessToken"]
    assert data["refreshToken"] != login_data["refreshToken"]
    assert data["sessionInactivityTimeout"] == 1800
    assert data["sessionAbsoluteTimeout"] == 43200
    assert sessao_nova_id != sessao_antiga_id
    assert (
        auth_http_context.SessionRepository.get_by_id(sessao_antiga_id).status
        == SessionStatus.EXPIRED
    )
    assert (
        auth_http_context.SessionRepository.get_by_id(sessao_nova_id).status
        == SessionStatus.ACTIVE
    )


def test_auth_refresh_sobre_sessao_revogada_retorna_erro_seguro(auth_http_context) -> None:
    login_data = auth_http_context.login()
    sessao_id = _session_id_do_access_token(auth_http_context, login_data["accessToken"])
    auth_http_context.SessionRepository.revoke(sessao_id, "admin")
    auth_http_context.Clock.CurrentTime += timedelta(seconds=1801)

    response = auth_http_context.Client.post(
        "/api/v1/auth/refresh",
        json={"refreshToken": login_data["refreshToken"]},
    )
    body = response.json()

    assert response.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_REFRESH_FAILED"
    assert (
        auth_http_context.SessionRepository.get_by_id(sessao_id).status == SessionStatus.REVOKED
    )


def test_auth_refresh_invalido_retorna_erro_seguro(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        "/api/v1/auth/refresh",
        json={"refreshToken": "refresh-token-invalido"},
    )
    body = response.json()

    assert response.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_REFRESH_FAILED"


def _post_refresh(auth_http_context, refresh_token: str):
    return auth_http_context.Client.post("/api/v1/auth/refresh", json={"refreshToken": refresh_token})


def _revoke_device(auth_http_context, device_identifier: str) -> None:
    device = auth_http_context.DeviceRepository.get_by_user_and_identifier(
        auth_http_context.User.user_id,
        device_identifier,
    )
    assert device is not None
    device.revoke(at=auth_http_context.Clock.CurrentTime, reason="teste")
    auth_http_context.DeviceRepository.save(device)


def test_auth_refresh_com_campo_pascal_case_retorna_validacao(auth_http_context) -> None:
    # TASK-AUTH-016 antecipa o camelCase do corpo de renovacao (ADR-010); o campo em
    # PascalCase e desconhecido e recusado com HTTP 400 (ADR-011, TASK-AUTH-025).
    login_data = auth_http_context.login()

    response = auth_http_context.Client.post(
        "/api/v1/auth/refresh",
        json={"RefreshToken": login_data["refreshToken"]},
    )

    assert response.status_code == 400

    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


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
