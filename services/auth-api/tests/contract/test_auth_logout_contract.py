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
    session_id = _session_id_from_access_token(auth_http_context, login_data["accessToken"])
    refresh_record_before = auth_http_context.RefreshTokenRepository.find_by_hash(
        auth_http_context.TokenService.hash_refresh_token(login_data["refreshToken"])
    )

    assert refresh_record_before is not None
    assert refresh_record_before.status == RefreshTokenStatus.ACTIVE

    response = auth_http_context.Client.post(
        "/auth/logout",
        headers=_bearer(login_data["accessToken"]),
    )

    body = response.json()
    data = body["data"]
    session_after_logout = auth_http_context.SessionRepository.get_by_id(session_id)
    refresh_record_after = auth_http_context.RefreshTokenRepository.find_by_hash(
        auth_http_context.TokenService.hash_refresh_token(login_data["refreshToken"])
    )

    assert response.status_code == 200
    assert body["success"] is True
    assert data["LoggedOut"] is True
    assert data["SessionId"] == session_id
    assert session_after_logout is not None
    assert session_after_logout.status == SessionStatus.LOGGED_OUT
    assert refresh_record_after is not None
    assert refresh_record_after.status == RefreshTokenStatus.REVOKED
    assert "accessToken" not in data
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
        headers=_bearer(login_data["accessToken"]),
    )
    body = response.json()

    assert response.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_auth_logout_faz_auth_me_e_refresh_falharem(
    auth_http_context,
) -> None:
    login_data = auth_http_context.login()

    logout_response = auth_http_context.Client.post(
        "/auth/logout",
        headers=_bearer(login_data["accessToken"]),
    )
    me_response = auth_http_context.Client.get(
        "/auth/me",
        headers=_bearer(login_data["accessToken"]),
    )
    refresh_response = auth_http_context.Client.post(
        "/auth/refresh",
        json={"refreshToken": login_data["refreshToken"]},
    )

    assert logout_response.status_code == 200
    assert me_response.status_code == 401
    assert me_response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"
    assert refresh_response.status_code == 401
    assert refresh_response.json()["error"]["code"] == "AUTH_REFRESH_FAILED"


def test_auth_logout_bem_sucedido_nao_revive_a_sessao_pela_atividade(
    auth_http_context,
) -> None:
    # O logout e uma requisicao autenticada bem-sucedida, entao o middleware agenda a
    # gravacao de atividade. Como o repositorio so altera sessao ACTIVE, o background
    # nao altera nada e nao ressuscita a sessao encerrada.
    login_data = auth_http_context.login()
    session_id = _session_id_from_access_token(auth_http_context, login_data["accessToken"])
    atividade_antes = auth_http_context.SessionRepository.get_by_id(session_id).last_activity_at
    auth_http_context.Clock.CurrentTime += timedelta(minutes=5)

    logout_response = auth_http_context.Client.post(
        "/auth/logout",
        headers=_bearer(login_data["accessToken"]),
    )
    sessao = auth_http_context.SessionRepository.get_by_id(session_id)

    assert logout_response.status_code == 200
    assert sessao.status == SessionStatus.LOGGED_OUT
    assert sessao.last_activity_at == atividade_antes


def test_auth_logout_nao_encerra_outra_sessao_do_mesmo_usuario(
    auth_http_context,
) -> None:
    primeiro_login = auth_http_context.login()
    segundo_login = auth_http_context.login()
    primeiro_session_id = _session_id_from_access_token(
        auth_http_context,
        primeiro_login["accessToken"],
    )
    segundo_session_id = _session_id_from_access_token(
        auth_http_context,
        segundo_login["accessToken"],
    )

    response = auth_http_context.Client.post(
        "/auth/logout",
        headers=_bearer(primeiro_login["accessToken"]),
    )
    me_segunda_sessao_response = auth_http_context.Client.get(
        "/auth/me",
        headers=_bearer(segundo_login["accessToken"]),
    )
    refresh_segunda_sessao_response = auth_http_context.Client.post(
        "/auth/refresh",
        json={"refreshToken": segundo_login["refreshToken"]},
    )
    primeira_sessao = auth_http_context.SessionRepository.get_by_id(primeiro_session_id)
    segunda_sessao = auth_http_context.SessionRepository.get_by_id(segundo_session_id)
    primeiro_refresh = auth_http_context.RefreshTokenRepository.find_by_hash(
        auth_http_context.TokenService.hash_refresh_token(primeiro_login["refreshToken"])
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
