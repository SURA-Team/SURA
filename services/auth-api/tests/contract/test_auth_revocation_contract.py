from __future__ import annotations

import logging
from dataclasses import replace

import pytest

from auth_api.api.dependencies import get_auth_service, get_auth_settings
from auth_api.domain.audit import AuditEventType
from auth_api.domain.refresh_token import RefreshTokenStatus
from auth_api.main import app

# TASK-AUTH-016: revogacao por sessao, dispositivo e usuario (ADR-005). A revogacao por
# usuario tem a rota interna da TASK-AUTH-031, chamada pelo Servico de Usuarios.

REVOKE_PATH = "/api/v1/auth/users/{user_id}/sessions/revoke"


def _auth_service():
    return app.dependency_overrides[get_auth_service]()


def _refresh(auth_http_context, refresh_token: str) -> int:
    return auth_http_context.Client.post(
        "/api/v1/auth/refresh",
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
    assert events[0].metadata["deviceId"] == device.device_id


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
    raw_token = auth_http_context.obtain_reset_token()

    response = auth_http_context.Client.post(
        "/api/v1/auth/password/reset",
        json={"resetToken": raw_token, "newPassword": "NovaSenha@123"},
    )

    assert response.status_code == 200
    assert _refresh(auth_http_context, primeiro["refreshToken"]) == 401
    assert _refresh(auth_http_context, segundo["refreshToken"]) == 401
    events = _events(auth_http_context, AuditEventType.USER_SESSIONS_REVOKED)
    assert len(events) == 1
    assert events[0].reason == "password_reset"


# --------------------------------------------------------------------------------------
# TASK-AUTH-031: rota interna de revogacao por usuario
# --------------------------------------------------------------------------------------


def _revoke(auth_http_context, *, key: str = "inativacao-001", user_id: str | None = None):
    return auth_http_context.Client.post(
        REVOKE_PATH.format(user_id=user_id or auth_http_context.User.user_id),
        headers={"Idempotency-Key": key},
    )


def _me(auth_http_context, access_token: str) -> int:
    return auth_http_context.Client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    ).status_code


def test_rota_interna_revoga_duas_sessoes_e_todos_os_refresh_tokens(auth_http_context) -> None:
    primeiro = auth_http_context.login(device_identifier="aparelho-001")
    segundo = auth_http_context.login(device_identifier="aparelho-002")

    response = _revoke(auth_http_context)

    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"userId": auth_http_context.User.user_id}}
    for dados in (primeiro, segundo):
        assert _refresh_record(auth_http_context, dados["refreshToken"]).status == RefreshTokenStatus.REVOKED
        # Assinatura valida e `exp` futuro nao bastam: a sessao revogada barra o access token.
        assert _me(auth_http_context, dados["accessToken"]) == 401

    refresh_response = auth_http_context.Client.post(
        "/api/v1/auth/refresh",
        json={"refreshToken": primeiro["refreshToken"]},
    )
    assert refresh_response.status_code == 401
    assert refresh_response.json()["error"]["code"] == "AUTH_REFRESH_FAILED"


def test_rota_interna_repetida_com_a_mesma_chave_devolve_o_mesmo_resultado(auth_http_context) -> None:
    dados = auth_http_context.login()

    primeira = _revoke(auth_http_context, key="inativacao-001")
    repetida = _revoke(auth_http_context, key="inativacao-001")

    assert primeira.status_code == repetida.status_code == 200
    assert primeira.json() == repetida.json()
    assert _me(auth_http_context, dados["accessToken"]) == 401
    assert _refresh(auth_http_context, dados["refreshToken"]) == 401


def test_rota_interna_sem_sessao_ativa_e_sucesso_idempotente(auth_http_context) -> None:
    response = _revoke(auth_http_context, user_id="usuario-sem-sessao")

    assert response.status_code == 200
    assert response.json()["data"] == {"userId": "usuario-sem-sessao"}


def test_rota_interna_audita_a_solicitacao_e_o_resultado(auth_http_context) -> None:
    auth_http_context.login()

    _revoke(auth_http_context, key="inativacao-042")

    events = _events(auth_http_context, AuditEventType.USER_SESSIONS_REVOKED)
    assert len(events) == 1
    assert events[0].success is True
    assert events[0].reason == "user_inactivated"
    assert events[0].metadata == {
        "idempotencyKey": "inativacao-042",
        "requestedBy": "usuarios",
        "sessionsRevoked": 1,
        "refreshTokensRevoked": 1,
    }


def test_falha_de_persistencia_nao_confirma_a_revogacao(
    auth_http_context,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    dados = auth_http_context.login()

    def falhar(user_id: str, reason: str):
        raise RuntimeError("falha injetada")

    monkeypatch.setattr(_auth_service()._session_refresh_unit, "revoke_user", falhar)

    response = _revoke(auth_http_context)

    assert response.status_code == 503
    assert response.json()["success"] is False
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    events = _events(auth_http_context, AuditEventType.USER_SESSIONS_REVOKED)
    assert [event.success for event in events] == [False]
    assert _me(auth_http_context, dados["accessToken"]) == 200


def test_logs_e_auditoria_da_revogacao_nao_contem_tokens(
    auth_http_context,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    dados = auth_http_context.login()
    caplog.set_level(logging.DEBUG)

    def falhar(user_id: str, reason: str):
        raise RuntimeError("falha injetada")

    # Sucesso e falha: os dois caminhos gravam auditoria, e a falha tambem gera log.
    _revoke(auth_http_context, key="inativacao-001")
    monkeypatch.setattr(_auth_service()._session_refresh_unit, "revoke_user", falhar)
    _revoke(auth_http_context, key="inativacao-002")

    registros = caplog.text + repr(auth_http_context.AuditRepository.list_events())
    assert dados["accessToken"] not in registros
    assert dados["refreshToken"] not in registros


def test_rota_interna_sem_chave_idempotente_e_recusada(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        REVOKE_PATH.format(user_id=auth_http_context.User.user_id),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert _events(auth_http_context, AuditEventType.USER_SESSIONS_REVOKED) == []


@pytest.mark.parametrize("ambiente", ["development", "production"])
def test_rota_interna_sem_token_de_servico_fora_de_local_e_teste_retorna_401(
    auth_http_context, ambiente: str
) -> None:
    # SPEC-004 (ADR-031): a rota existe fora de local e test e exige o token de servico.
    dados = auth_http_context.login()
    settings = app.dependency_overrides[get_auth_settings]()
    app.dependency_overrides[get_auth_settings] = lambda: replace(settings, sura_env=ambiente)

    sem_chave = auth_http_context.Client.post(REVOKE_PATH.format(user_id="user-001"))
    com_chave = _revoke(auth_http_context)

    assert sem_chave.status_code == com_chave.status_code == 401
    assert com_chave.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"
    assert _refresh(auth_http_context, dados["refreshToken"]) == 200
