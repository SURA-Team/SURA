from __future__ import annotations

from datetime import timedelta

import pytest

from auth_api.domain.refresh_token import RefreshTokenStatus
from auth_api.domain.session import SessionStatus
from auth_api.domain.user import User


def _bearer(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


def _tamper_token(token: str) -> str:
    replacement = "A" if token[-1] != "A" else "B"

    return f"{token[:-1]}{replacement}"


def _access_payload(auth_http_context, access_token: str) -> dict:
    payload = auth_http_context.TokenService.validate_access_token(
        access_token,
        current_time=auth_http_context.Clock.CurrentTime,
    )

    assert payload is not None

    return payload


def _session_id_from_access_token(auth_http_context, access_token: str) -> str:
    payload = _access_payload(auth_http_context, access_token)
    session_id = payload["session_id"]

    assert isinstance(session_id, str)

    return session_id


def _assert_auth_me_unauthorized(auth_http_context, headers: dict[str, str] | None = None) -> None:
    response = auth_http_context.Client.get("/auth/me", headers=headers or {})
    body = response.json()

    assert response.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_auth_me_com_access_token_valido_retorna_contexto_pascal_case(auth_http_context) -> None:
    login_data = auth_http_context.login()
    access_token = login_data["accessToken"]
    session_id = _session_id_from_access_token(auth_http_context, access_token)

    response = auth_http_context.Client.get("/auth/me", headers=_bearer(access_token))

    body = response.json()
    data = body["data"]

    assert response.status_code == 200
    assert body["success"] is True
    assert data["User"]["Id"] == auth_http_context.User.user_id
    assert data["User"]["Roles"] == ["OPERADOR"]
    assert data["Session"]["SessionId"] == session_id
    assert data["Session"]["SessionExpiresAt"] == login_data["SessionExpiresAt"]
    assert data["Session"]["SessionExpiresIn"] == 3600
    assert data["Session"]["ActivityPromptAfter"] == 2700
    assert data["Session"]["RequiresActivityConfirmation"] is False
    assert "accessToken" not in data
    assert "RefreshToken" not in data


def test_auth_me_com_access_token_do_refresh_preserva_roles(auth_http_context) -> None:
    login_data = auth_http_context.login()
    auth_http_context.Clock.CurrentTime += timedelta(minutes=10)
    refresh_response = auth_http_context.Client.post(
        "/auth/refresh",
        json={"RefreshToken": login_data["refreshToken"]},
    )

    assert refresh_response.status_code == 200

    refresh_data = refresh_response.json()["data"]
    me_response = auth_http_context.Client.get(
        "/auth/me",
        headers=_bearer(refresh_data["accessToken"]),
    )
    me_data = me_response.json()["data"]

    assert me_response.status_code == 200
    assert me_data["User"]["Id"] == auth_http_context.User.user_id
    assert me_data["User"]["Roles"] == ["OPERADOR"]


def test_auth_me_apos_refresh_preserva_roles_com_auth_service_recriado_por_request(
    auth_http_request_scoped_context,
) -> None:
    login_data = auth_http_request_scoped_context.login()
    access_me_response = auth_http_request_scoped_context.Client.get(
        "/auth/me",
        headers=_bearer(login_data["accessToken"]),
    )

    assert access_me_response.status_code == 200
    assert access_me_response.json()["data"]["User"]["Roles"] == ["OPERADOR"]

    auth_http_request_scoped_context.Clock.CurrentTime += timedelta(minutes=10)
    refresh_response = auth_http_request_scoped_context.Client.post(
        "/auth/refresh",
        json={"RefreshToken": login_data["refreshToken"]},
    )

    assert refresh_response.status_code == 200

    refresh_data = refresh_response.json()["data"]
    refreshed_me_response = auth_http_request_scoped_context.Client.get(
        "/auth/me",
        headers=_bearer(refresh_data["accessToken"]),
    )
    refreshed_me_data = refreshed_me_response.json()["data"]

    assert refreshed_me_response.status_code == 200
    assert refreshed_me_data["User"]["Id"] == auth_http_request_scoped_context.User.user_id
    assert refreshed_me_data["User"]["Roles"] == ["OPERADOR"]


def test_auth_me_apos_refresh_nao_inventa_roles_com_auth_service_recriado_por_request(
    auth_http_request_scoped_context_without_roles,
) -> None:
    login_data = auth_http_request_scoped_context_without_roles.login()
    auth_http_request_scoped_context_without_roles.Clock.CurrentTime += timedelta(minutes=10)
    refresh_response = auth_http_request_scoped_context_without_roles.Client.post(
        "/auth/refresh",
        json={"RefreshToken": login_data["refreshToken"]},
    )

    assert refresh_response.status_code == 200

    refresh_data = refresh_response.json()["data"]
    me_response = auth_http_request_scoped_context_without_roles.Client.get(
        "/auth/me",
        headers=_bearer(refresh_data["accessToken"]),
    )

    assert me_response.status_code == 200
    assert me_response.json()["data"]["User"]["Roles"] == []


@pytest.mark.parametrize(
    "Headers",
    [
        {},
        {"Authorization": "access-token-sem-bearer"},
        {"Authorization": "Bearer "},
    ],
)
def test_auth_me_rejeita_authorization_ausente_invalido_ou_bearer_vazio(
    auth_http_context,
    Headers: dict[str, str],
) -> None:
    _assert_auth_me_unauthorized(auth_http_context, Headers)


def test_auth_me_rejeita_access_token_expirado(auth_http_context) -> None:
    login_data = auth_http_context.login()
    auth_http_context.Clock.CurrentTime += timedelta(seconds=901)

    _assert_auth_me_unauthorized(auth_http_context, _bearer(login_data["accessToken"]))


def test_auth_me_rejeita_access_token_com_assinatura_invalida(auth_http_context) -> None:
    login_data = auth_http_context.login()

    _assert_auth_me_unauthorized(
        auth_http_context,
        _bearer(_tamper_token(login_data["accessToken"])),
    )


def test_auth_me_rejeita_refresh_token_usado_como_bearer(auth_http_context) -> None:
    login_data = auth_http_context.login()

    _assert_auth_me_unauthorized(auth_http_context, _bearer(login_data["refreshToken"]))


def test_auth_me_rejeita_access_token_com_session_id_inexistente(auth_http_context) -> None:
    login_data = auth_http_context.login()
    access_token = auth_http_context.TokenService.generate_access_token(
        auth_http_context.User,
        session_id="session-inexistente",
        issued_at=auth_http_context.Clock.CurrentTime,
    )

    assert access_token != login_data["accessToken"]

    _assert_auth_me_unauthorized(auth_http_context, _bearer(access_token))


def test_auth_me_rejeita_access_token_sem_session_id(auth_http_context) -> None:
    access_token = auth_http_context.TokenService.generate_access_token(
        auth_http_context.User,
        session_id=None,
        issued_at=auth_http_context.Clock.CurrentTime,
    )

    _assert_auth_me_unauthorized(auth_http_context, _bearer(access_token))


def test_auth_me_rejeita_sessao_expirada_mesmo_com_access_token_valido(auth_http_context) -> None:
    login_data = auth_http_context.login()
    session_id = _session_id_from_access_token(auth_http_context, login_data["accessToken"])
    auth_http_context.Clock.CurrentTime += timedelta(seconds=3601)
    fresh_access_token = auth_http_context.TokenService.generate_access_token(
        auth_http_context.User,
        session_id=session_id,
        issued_at=auth_http_context.Clock.CurrentTime,
    )

    _assert_auth_me_unauthorized(auth_http_context, _bearer(fresh_access_token))

    session = auth_http_context.SessionRepository.get_by_id(session_id)

    assert session is not None
    assert session.status == SessionStatus.EXPIRED


@pytest.mark.parametrize(
    "Status",
    [SessionStatus.REVOKED, SessionStatus.COMPROMISED, SessionStatus.LOGGED_OUT],
)
def test_auth_me_rejeita_sessao_revogada_comprometida_ou_em_logout(
    auth_http_context,
    Status: SessionStatus,
) -> None:
    login_data = auth_http_context.login()
    session_id = _session_id_from_access_token(auth_http_context, login_data["accessToken"])
    session = auth_http_context.SessionRepository.get_by_id(session_id)

    assert session is not None

    if Status == SessionStatus.REVOKED:
        session.revoke(at=auth_http_context.Clock.CurrentTime, reason="teste")
    elif Status == SessionStatus.COMPROMISED:
        session.mark_compromised(at=auth_http_context.Clock.CurrentTime, reason="teste")
    else:
        session.mark_logged_out(at=auth_http_context.Clock.CurrentTime, reason="teste")

    auth_http_context.SessionRepository.save(session)

    _assert_auth_me_unauthorized(auth_http_context, _bearer(login_data["accessToken"]))


def test_auth_me_rejeita_user_id_divergente_da_sessao(auth_http_context) -> None:
    login_data = auth_http_context.login()
    session_id = _session_id_from_access_token(auth_http_context, login_data["accessToken"])
    usuario_divergente = User(
        user_id="user-002",
        email="bob@example.com",
        password_hash="hashed-password",
        roles=("OPERADOR",),
    )
    access_token = auth_http_context.TokenService.generate_access_token(
        usuario_divergente,
        session_id=session_id,
        issued_at=auth_http_context.Clock.CurrentTime,
    )

    _assert_auth_me_unauthorized(auth_http_context, _bearer(access_token))


def test_regressoes_parte8_preservam_refresh_confirm_activity_e_health(
    auth_http_context,
) -> None:
    login_data = auth_http_context.login()
    session_expires_at = login_data["SessionExpiresAt"]
    refresh_token = login_data["refreshToken"]
    auth_http_context.Clock.CurrentTime += timedelta(minutes=10)

    refresh_response = auth_http_context.Client.post(
        "/auth/refresh",
        json={"RefreshToken": refresh_token},
    )
    refresh_data = refresh_response.json()["data"]

    assert refresh_response.status_code == 200
    assert refresh_data["accessToken"]
    assert refresh_data["refreshToken"]
    assert refresh_data["refreshToken"] != refresh_token
    assert refresh_data["SessionExpiresAt"] == session_expires_at
    assert refresh_data["SessionExpiresIn"] == 3000

    current_refresh_token = refresh_data["refreshToken"]
    refresh_hash = auth_http_context.TokenService.hash_refresh_token(current_refresh_token)
    refresh_record_before = auth_http_context.RefreshTokenRepository.find_by_hash(refresh_hash)

    assert refresh_record_before is not None

    auth_http_context.Clock.CurrentTime += timedelta(minutes=40)
    confirm_response = auth_http_context.Client.post(
        "/auth/session/confirm-activity",
        json={"RefreshToken": current_refresh_token},
    )
    confirm_data = confirm_response.json()["data"]
    refresh_record_after = auth_http_context.RefreshTokenRepository.find_by_hash(refresh_hash)
    health_response = auth_http_context.Client.get("/health")

    assert confirm_response.status_code == 200
    assert "accessToken" not in confirm_data
    assert "RefreshToken" not in confirm_data
    assert "TokenType" not in confirm_data
    assert refresh_record_after is not None
    assert refresh_record_after.refresh_token_id == refresh_record_before.refresh_token_id
    assert refresh_record_after.token_hash == refresh_record_before.token_hash
    assert refresh_record_after.status == RefreshTokenStatus.ACTIVE
    assert refresh_record_after.replaced_by_token_id is None
    assert health_response.status_code == 200
