from __future__ import annotations

from datetime import timedelta

from auth_api.domain.refresh_token import RefreshTokenStatus
from auth_api.domain.session import SessionStatus


def _bearer(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


def _session_id_from_access_token(auth_http_context, access_token: str) -> str:
    payload = auth_http_context.TokenService.validate_access_token(
        access_token,
        current_time=auth_http_context.Clock.CurrentTime,
    )

    assert payload is not None

    session_id = payload["session_id"]

    assert isinstance(session_id, str)

    return session_id


def test_auth_logout_valido_revoga_sessao_atual_e_refresh_tokens(
    auth_http_context,
) -> None:
    login_data = auth_http_context.login()
    session_id = _session_id_from_access_token(auth_http_context, login_data["AccessToken"])
    refresh_record_before = auth_http_context.RefreshTokenRepository.find_by_hash(
        auth_http_context.TokenService.hash_refresh_token(login_data["RefreshToken"])
    )

    assert refresh_record_before is not None
    assert refresh_record_before.status == RefreshTokenStatus.ACTIVE

    response = auth_http_context.Client.post(
        "/auth/logout",
        headers=_bearer(login_data["AccessToken"]),
    )

    body = response.json()
    data = body["data"]
    session_after_logout = auth_http_context.SessionRepository.get_by_id(session_id)
    refresh_record_after = auth_http_context.RefreshTokenRepository.find_by_hash(
        auth_http_context.TokenService.hash_refresh_token(login_data["RefreshToken"])
    )

    assert response.status_code == 200
    assert body["success"] is True
    assert data["LoggedOut"] is True
    assert data["SessionId"] == session_id
    assert session_after_logout is not None
    assert session_after_logout.status == SessionStatus.LOGGED_OUT
    assert refresh_record_after is not None
    assert refresh_record_after.status == RefreshTokenStatus.REVOKED
    assert "AccessToken" not in data
    assert "RefreshToken" not in data


def test_auth_logout_sem_authorization_retorna_401(auth_http_context) -> None:
    response = auth_http_context.Client.post("/auth/logout")
    body = response.json()

    assert response.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_auth_logout_com_access_token_expirado_retorna_401(auth_http_context) -> None:
    login_data = auth_http_context.login()
    auth_http_context.Clock.CurrentTime += timedelta(seconds=901)

    response = auth_http_context.Client.post(
        "/auth/logout",
        headers=_bearer(login_data["AccessToken"]),
    )
    body = response.json()

    assert response.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_auth_logout_faz_auth_me_refresh_e_confirm_activity_falharem(
    auth_http_context,
) -> None:
    login_data = auth_http_context.login()

    logout_response = auth_http_context.Client.post(
        "/auth/logout",
        headers=_bearer(login_data["AccessToken"]),
    )
    me_response = auth_http_context.Client.get(
        "/auth/me",
        headers=_bearer(login_data["AccessToken"]),
    )
    refresh_response = auth_http_context.Client.post(
        "/auth/refresh",
        json={"RefreshToken": login_data["RefreshToken"]},
    )
    confirm_activity_response = auth_http_context.Client.post(
        "/auth/session/confirm-activity",
        json={"RefreshToken": login_data["RefreshToken"]},
    )

    assert logout_response.status_code == 200
    assert me_response.status_code == 401
    assert me_response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"
    assert refresh_response.status_code == 401
    assert refresh_response.json()["error"]["code"] == "AUTH_REFRESH_FAILED"
    assert confirm_activity_response.status_code == 401
    assert confirm_activity_response.json()["error"]["code"] == "AUTH_CONFIRM_ACTIVITY_FAILED"


def test_auth_logout_nao_encerra_outra_sessao_do_mesmo_usuario(
    auth_http_context,
) -> None:
    primeiro_login = auth_http_context.login()
    segundo_login = auth_http_context.login()
    primeiro_session_id = _session_id_from_access_token(
        auth_http_context,
        primeiro_login["AccessToken"],
    )
    segundo_session_id = _session_id_from_access_token(
        auth_http_context,
        segundo_login["AccessToken"],
    )

    response = auth_http_context.Client.post(
        "/auth/logout",
        headers=_bearer(primeiro_login["AccessToken"]),
    )
    me_segunda_sessao_response = auth_http_context.Client.get(
        "/auth/me",
        headers=_bearer(segundo_login["AccessToken"]),
    )
    refresh_segunda_sessao_response = auth_http_context.Client.post(
        "/auth/refresh",
        json={"RefreshToken": segundo_login["RefreshToken"]},
    )
    primeira_sessao = auth_http_context.SessionRepository.get_by_id(primeiro_session_id)
    segunda_sessao = auth_http_context.SessionRepository.get_by_id(segundo_session_id)
    primeiro_refresh = auth_http_context.RefreshTokenRepository.find_by_hash(
        auth_http_context.TokenService.hash_refresh_token(primeiro_login["RefreshToken"])
    )

    assert response.status_code == 200
    assert me_segunda_sessao_response.status_code == 200
    assert refresh_segunda_sessao_response.status_code == 200
    assert primeira_sessao is not None
    assert segunda_sessao is not None
    assert primeiro_refresh is not None
    assert primeira_sessao.status == SessionStatus.LOGGED_OUT
    assert segunda_sessao.status == SessionStatus.ACTIVE
    assert primeiro_refresh.status == RefreshTokenStatus.REVOKED
