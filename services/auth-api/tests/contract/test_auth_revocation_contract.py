from __future__ import annotations

from auth_api.api.dependencies import get_auth_service
from auth_api.domain.audit import AuditEventType
from auth_api.domain.refresh_token import RefreshTokenStatus
from auth_api.main import app

# TASK-AUTH-016: revogacao por sessao, dispositivo e usuario (ADR-005). Os casos de uso
# nao tem rota; o disparo por outra rota ou servico fica para outra Task.


def _auth_service():
    return app.dependency_overrides[get_auth_service]()


def _refresh(auth_http_context, refresh_token: str) -> int:
    return auth_http_context.Client.post(
        "/auth/refresh",
        json={"refreshToken": refresh_token},
    ).status_code


def _refresh_record(auth_http_context, refresh_token: str):
    record = auth_http_context.RefreshTokenRepository.find_by_hash(
        auth_http_context.TokenService.hash_refresh_token(refresh_token)
    )
    assert record is not None
    return record


def _events(auth_http_context, event_type: AuditEventType) -> list:
    return [
        event
        for event in auth_http_context.AuditRepository.list_events()
        if event.event_type == event_type
    ]


def test_revogar_dispositivo_alcanca_so_as_sessoes_e_tokens_dele(auth_http_context) -> None:
    primeiro = auth_http_context.login(device_identifier="aparelho-001")
    segundo = auth_http_context.login(device_identifier="aparelho-001")
    outro = auth_http_context.login(device_identifier="aparelho-002")

    result = _auth_service().revoke_device(
        auth_http_context.User.user_id,
        "aparelho-001",
        reason="device_revoked",
    )

    assert result.found is True
    assert result.sessions_revoked == 2
    assert result.refresh_tokens_revoked == 2
    assert _refresh_record(auth_http_context, primeiro["refreshToken"]).status == RefreshTokenStatus.REVOKED
    assert _refresh_record(auth_http_context, segundo["refreshToken"]).status == RefreshTokenStatus.REVOKED
    assert _refresh_record(auth_http_context, outro["refreshToken"]).status == RefreshTokenStatus.ACTIVE
    assert _refresh(auth_http_context, primeiro["refreshToken"]) == 401
    assert _refresh(auth_http_context, outro["refreshToken"]) == 200
    device = auth_http_context.DeviceRepository.get_by_user_and_identifier(
        auth_http_context.User.user_id,
        "aparelho-001",
    )
    assert device is not None
    assert device.is_revoked() is True
    events = _events(auth_http_context, AuditEventType.DEVICE_REVOKED)
    assert len(events) == 1
    assert events[0].metadata["device_id"] == device.device_id


def test_revogar_dispositivo_inexistente_nao_altera_nada(auth_http_context) -> None:
    login_data = auth_http_context.login(device_identifier="aparelho-001")

    result = _auth_service().revoke_device(
        auth_http_context.User.user_id,
        "aparelho-desconhecido",
        reason="device_revoked",
    )

    assert result.found is False
    assert _events(auth_http_context, AuditEventType.DEVICE_REVOKED) == []
    assert _refresh(auth_http_context, login_data["refreshToken"]) == 200


def test_revogar_sessao_alcanca_so_os_tokens_dela(auth_http_context) -> None:
    revogada = auth_http_context.login(device_identifier="aparelho-001")
    mantida = auth_http_context.login(device_identifier="aparelho-001")
    session_id = _refresh_record(auth_http_context, revogada["refreshToken"]).session_id

    result = _auth_service().revoke_session(session_id, reason="session_revoked")

    assert result.found is True
    assert result.sessions_revoked == 1
    assert result.refresh_tokens_revoked == 1
    assert _refresh(auth_http_context, revogada["refreshToken"]) == 401
    assert _refresh(auth_http_context, mantida["refreshToken"]) == 200
    assert len(_events(auth_http_context, AuditEventType.SESSION_REVOKED)) == 1


def test_revogar_usuario_alcanca_todos_os_dispositivos(auth_http_context) -> None:
    primeiro = auth_http_context.login(device_identifier="aparelho-001")
    segundo = auth_http_context.login(device_identifier="aparelho-002")

    result = _auth_service().revoke_user(auth_http_context.User.user_id, reason="user_inactivated")

    assert result.sessions_revoked == 2
    assert result.refresh_tokens_revoked == 2
    assert _refresh(auth_http_context, primeiro["refreshToken"]) == 401
    assert _refresh(auth_http_context, segundo["refreshToken"]) == 401
    assert len(_events(auth_http_context, AuditEventType.USER_SESSIONS_REVOKED)) == 1


def test_redefinicao_de_senha_revoga_tokens_de_todos_os_dispositivos(auth_http_context) -> None:
    primeiro = auth_http_context.login(device_identifier="aparelho-001")
    segundo = auth_http_context.login(device_identifier="aparelho-002")
    auth_http_context.Client.post("/auth/password/forgot", json={"Email": auth_http_context.User.email})
    raw_token = auth_http_context.PasswordResetEmailSender.Emails[-1].RawToken

    response = auth_http_context.Client.post(
        "/auth/password/reset",
        json={"ResetToken": raw_token, "NewPassword": "NovaSenha@123"},
    )

    assert response.status_code == 200
    assert _refresh(auth_http_context, primeiro["refreshToken"]) == 401
    assert _refresh(auth_http_context, segundo["refreshToken"]) == 401
    events = _events(auth_http_context, AuditEventType.USER_SESSIONS_REVOKED)
    assert len(events) == 1
    assert events[0].reason == "password_reset"
