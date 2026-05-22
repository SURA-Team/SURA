from __future__ import annotations

from datetime import timedelta

import pytest

from auth_api.domain.refresh_token import RefreshTokenStatus


def test_auth_confirm_activity_valida_refresh_e_retorna_apenas_dados_de_sessao(
    auth_http_context,
) -> None:
    login_data = auth_http_context.login()
    refresh_token = login_data["RefreshToken"]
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
    assert "AccessToken" not in data
    assert "RefreshToken" not in data
    assert "TokenType" not in data
    assert refresh_record_after is not None
    assert refresh_record_after.refresh_token_id == refresh_record_before.refresh_token_id
    assert refresh_record_after.token_hash == refresh_record_before.token_hash
    assert refresh_record_after.status == RefreshTokenStatus.ACTIVE
    assert refresh_record_after.replaced_by_token_id is None


def test_auth_confirm_activity_nao_rotaciona_refresh_token(auth_http_context) -> None:
    login_data = auth_http_context.login()
    refresh_token = login_data["RefreshToken"]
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


def test_auth_confirm_activity_com_sessao_expirada_retorna_erro_seguro(auth_http_context) -> None:
    login_data = auth_http_context.login()
    auth_http_context.Clock.CurrentTime += timedelta(seconds=3601)

    response = auth_http_context.Client.post(
        "/auth/session/confirm-activity",
        json={"RefreshToken": login_data["RefreshToken"]},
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
    refresh_token = login_data["RefreshToken"]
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
    refresh_token = login_data["RefreshToken"]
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
        json={"RefreshToken": login_data["RefreshToken"]},
    )

    assert response.status_code == 200
