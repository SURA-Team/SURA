from __future__ import annotations

from datetime import timedelta

import pytest

from auth_api.domain.refresh_token import RefreshTokenStatus
from auth_api.domain.session import SessionStatus


def test_auth_confirm_activity_valida_refresh_e_retorna_apenas_dados_de_sessao(
    auth_http_context,
) -> None:
    login_data = auth_http_context.login()
    refresh_token = login_data["refreshToken"]
    token_hash = auth_http_context.TokenService.hash_refresh_token(refresh_token)
    refresh_record_before = auth_http_context.RefreshTokenRepository.find_by_hash(token_hash)

    assert refresh_record_before is not None

    auth_http_context.Clock.CurrentTime += timedelta(minutes=50)
    response = auth_http_context.Client.post(
        "/auth/session/confirm-activity",
        json={"RefreshToken": refresh_token},
    )

    body = response.json()
    data = body["data"]
    refresh_record_after = auth_http_context.RefreshTokenRepository.find_by_hash(token_hash)

    assert response.status_code == 200
    assert body["success"] is True
    assert data["SessionExpiresAt"]
    assert data["SessionExpiresIn"] == 3600
    assert data["ActivityPromptAfter"] == 2700
    assert data["RequiresActivityConfirmation"] is False
    assert "accessToken" not in data
    assert "RefreshToken" not in data
    assert "TokenType" not in data
    assert refresh_record_after is not None
    assert refresh_record_after.refresh_token_id == refresh_record_before.refresh_token_id
    assert refresh_record_after.token_hash == refresh_record_before.token_hash
    assert refresh_record_after.status == RefreshTokenStatus.ACTIVE
    assert refresh_record_after.replaced_by_token_id is None


def test_auth_confirm_activity_nao_rotaciona_refresh_token(auth_http_context) -> None:
    login_data = auth_http_context.login()
    refresh_token = login_data["refreshToken"]
    auth_http_context.Clock.CurrentTime += timedelta(minutes=50)

    response = auth_http_context.Client.post(
        "/auth/session/confirm-activity",
        json={"RefreshToken": refresh_token},
    )

    refresh_record = auth_http_context.RefreshTokenRepository.find_by_hash(
        auth_http_context.TokenService.hash_refresh_token(refresh_token)
    )

    assert response.status_code == 200
    assert refresh_record is not None
    assert refresh_record.status == RefreshTokenStatus.ACTIVE
    assert refresh_record.replaced_by_token_id is None


def test_auth_confirm_activity_nao_consumo_refresh_e_refresh_posterior_rotaciona(
    auth_http_context,
) -> None:
    login_data = auth_http_context.login()
    refresh_token = login_data["refreshToken"]
    refresh_hash = auth_http_context.TokenService.hash_refresh_token(refresh_token)
    refresh_record_before = auth_http_context.RefreshTokenRepository.find_by_hash(refresh_hash)

    assert refresh_record_before is not None

    auth_http_context.Clock.CurrentTime += timedelta(minutes=50)
    confirm_response = auth_http_context.Client.post(
        "/auth/session/confirm-activity",
        json={"RefreshToken": refresh_token},
    )
    confirm_data = confirm_response.json()["data"]
    refresh_record_after_confirm = auth_http_context.RefreshTokenRepository.find_by_hash(
        refresh_hash
    )
    session_after_confirm = auth_http_context.SessionRepository.get_by_id(
        refresh_record_before.session_id
    )

    assert confirm_response.status_code == 200
    assert "accessToken" not in confirm_data
    assert "RefreshToken" not in confirm_data
    assert "TokenType" not in confirm_data
    assert refresh_record_after_confirm is not None
    assert refresh_record_after_confirm.refresh_token_id == refresh_record_before.refresh_token_id
    assert refresh_record_after_confirm.token_hash == refresh_record_before.token_hash
    assert refresh_record_after_confirm.status == RefreshTokenStatus.ACTIVE
    assert refresh_record_after_confirm.replaced_by_token_id is None
    assert refresh_record_after_confirm.revoked_at is None
    assert refresh_record_after_confirm.reuse_detected_at is None
    assert session_after_confirm is not None

    session_expires_at_after_confirm = session_after_confirm.expires_at

    auth_http_context.Clock.CurrentTime += timedelta(minutes=1)
    refresh_response = auth_http_context.Client.post(
        "/auth/refresh",
        json={"RefreshToken": refresh_token},
    )
    refresh_data = refresh_response.json()["data"]
    refresh_record_after_refresh = auth_http_context.RefreshTokenRepository.find_by_hash(
        refresh_hash
    )
    new_refresh_record = auth_http_context.RefreshTokenRepository.find_by_hash(
        auth_http_context.TokenService.hash_refresh_token(refresh_data["refreshToken"])
    )
    session_after_refresh = auth_http_context.SessionRepository.get_by_id(
        refresh_record_before.session_id
    )

    assert refresh_response.status_code == 200
    assert refresh_data["accessToken"]
    assert refresh_data["refreshToken"]
    assert refresh_data["refreshToken"] != refresh_token
    assert refresh_data["SessionExpiresAt"] == session_expires_at_after_confirm.isoformat()
    assert refresh_record_after_refresh is not None
    assert new_refresh_record is not None
    assert refresh_record_after_refresh.status == RefreshTokenStatus.ROTATED
    assert refresh_record_after_refresh.replaced_by_token_id == new_refresh_record.refresh_token_id
    assert new_refresh_record.status == RefreshTokenStatus.ACTIVE
    assert session_after_refresh is not None
    assert session_after_refresh.expires_at == session_expires_at_after_confirm

    auth_http_context.Clock.CurrentTime += timedelta(minutes=1)
    reuse_response = auth_http_context.Client.post(
        "/auth/refresh",
        json={"RefreshToken": refresh_token},
    )
    refresh_record_after_reuse = auth_http_context.RefreshTokenRepository.find_by_hash(
        refresh_hash
    )
    new_refresh_record_after_reuse = auth_http_context.RefreshTokenRepository.find_by_hash(
        auth_http_context.TokenService.hash_refresh_token(refresh_data["refreshToken"])
    )
    session_after_reuse = auth_http_context.SessionRepository.get_by_id(
        refresh_record_before.session_id
    )

    assert reuse_response.status_code == 401
    assert refresh_record_after_reuse is not None
    assert new_refresh_record_after_reuse is not None
    assert session_after_reuse is not None
    assert refresh_record_after_reuse.status == RefreshTokenStatus.REUSED
    assert new_refresh_record_after_reuse.status == RefreshTokenStatus.REVOKED
    assert session_after_reuse.status == SessionStatus.COMPROMISED


def test_auth_confirm_activity_com_sessao_expirada_retorna_erro_seguro(auth_http_context) -> None:
    login_data = auth_http_context.login()
    auth_http_context.Clock.CurrentTime += timedelta(seconds=3601)

    response = auth_http_context.Client.post(
        "/auth/session/confirm-activity",
        json={"RefreshToken": login_data["refreshToken"]},
    )
    body = response.json()

    assert response.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_CONFIRM_ACTIVITY_FAILED"


def test_auth_confirm_activity_com_refresh_invalido_retorna_erro_seguro(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        "/auth/session/confirm-activity",
        json={"RefreshToken": "refresh-token-invalido"},
    )
    body = response.json()

    assert response.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_CONFIRM_ACTIVITY_FAILED"


def test_auth_confirm_activity_com_refresh_rotacionado_retorna_erro_sem_reuse(
    auth_http_context,
) -> None:
    login_data = auth_http_context.login()
    refresh_token = login_data["refreshToken"]
    auth_http_context.Clock.CurrentTime += timedelta(minutes=10)
    refresh_response = auth_http_context.Client.post(
        "/auth/refresh",
        json={"RefreshToken": refresh_token},
    )

    assert refresh_response.status_code == 200

    response = auth_http_context.Client.post(
        "/auth/session/confirm-activity",
        json={"RefreshToken": refresh_token},
    )
    refresh_record = auth_http_context.RefreshTokenRepository.find_by_hash(
        auth_http_context.TokenService.hash_refresh_token(refresh_token)
    )
    body = response.json()

    assert response.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_CONFIRM_ACTIVITY_FAILED"
    assert refresh_record is not None
    assert refresh_record.status == RefreshTokenStatus.ROTATED


@pytest.mark.parametrize(
    "Status",
    [RefreshTokenStatus.REVOKED, RefreshTokenStatus.REUSED],
)
def test_auth_confirm_activity_com_refresh_revogado_ou_reutilizado_retorna_erro_seguro(
    auth_http_context,
    Status: RefreshTokenStatus,
) -> None:
    login_data = auth_http_context.login()
    refresh_token = login_data["refreshToken"]
    refresh_record = auth_http_context.RefreshTokenRepository.find_by_hash(
        auth_http_context.TokenService.hash_refresh_token(refresh_token)
    )

    assert refresh_record is not None

    if Status == RefreshTokenStatus.REVOKED:
        auth_http_context.RefreshTokenRepository.mark_revoked(
            refresh_record.refresh_token_id,
            auth_http_context.Clock.CurrentTime,
            "teste",
        )
    else:
        auth_http_context.RefreshTokenRepository.mark_reused(
            refresh_record.refresh_token_id,
            auth_http_context.Clock.CurrentTime,
        )

    response = auth_http_context.Client.post(
        "/auth/session/confirm-activity",
        json={"RefreshToken": refresh_token},
    )
    body = response.json()

    assert response.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_CONFIRM_ACTIVITY_FAILED"


def test_auth_confirm_activity_sem_authorization_header(auth_http_context) -> None:
    login_data = auth_http_context.login()

    response = auth_http_context.Client.post(
        "/auth/session/confirm-activity",
        json={"RefreshToken": login_data["refreshToken"]},
    )

    assert response.status_code == 200
