from __future__ import annotations

from datetime import timedelta

from auth_api.api.dependencies import get_auth_settings
from auth_api.domain.refresh_token import RefreshTokenStatus
from auth_api.domain.session import SessionStatus
from auth_api.settings import AuthSettings


def _override_settings(auth_http_context, settings: AuthSettings) -> None:
    auth_http_context.Client.app.dependency_overrides[get_auth_settings] = lambda: settings


def _assert_rate_limited(response) -> None:
    body = response.json()

    assert response.status_code == 429
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_RATE_LIMIT_EXCEEDED"
    assert body["error"]["message"] == "Muitas tentativas. Tente novamente mais tarde."


def test_auth_login_retorna_429_e_nao_verifica_senha_apos_limite(auth_http_context) -> None:
    auth_http_context.PasswordService.VerificationResult = False

    responses = [
        auth_http_context.Client.post(
            "/auth/login",
            json={
                "Email": auth_http_context.User.email,
                "Password": "senha-incorreta",
            },
        )
        for _ in range(6)
    ]

    assert [response.status_code for response in responses[:5]] == [401, 401, 401, 401, 401]
    _assert_rate_limited(responses[5])
    assert auth_http_context.PasswordService.VerificationCalls == 5


def test_auth_refresh_retorna_429_e_nao_executa_reuse_quando_bloqueado(
    auth_http_context,
) -> None:
    _override_settings(
        auth_http_context,
        AuthSettings(refresh_rate_limit_max_requests=1),
    )
    login_data = auth_http_context.login()
    auth_http_context.Clock.CurrentTime += timedelta(minutes=10)
    primeiro_refresh = auth_http_context.Client.post(
        "/auth/refresh",
        json={"RefreshToken": login_data["RefreshToken"]},
    )

    assert primeiro_refresh.status_code == 200

    auth_http_context.Clock.CurrentTime += timedelta(minutes=1)
    segundo_refresh = auth_http_context.Client.post(
        "/auth/refresh",
        json={"RefreshToken": login_data["RefreshToken"]},
    )
    refresh_antigo = auth_http_context.RefreshTokenRepository.find_by_hash(
        auth_http_context.TokenService.hash_refresh_token(login_data["RefreshToken"])
    )

    assert refresh_antigo is not None

    session = auth_http_context.SessionRepository.get_by_id(refresh_antigo.session_id)

    _assert_rate_limited(segundo_refresh)
    assert refresh_antigo.status == RefreshTokenStatus.ROTATED
    assert session is not None
    assert session.status == SessionStatus.ACTIVE


def test_auth_confirm_activity_retorna_429_e_nao_estende_sessao_quando_bloqueado(
    auth_http_context,
) -> None:
    _override_settings(
        auth_http_context,
        AuthSettings(confirm_activity_rate_limit_max_requests=1),
    )
    login_data = auth_http_context.login()
    refresh_token = login_data["RefreshToken"]
    refresh_record = auth_http_context.RefreshTokenRepository.find_by_hash(
        auth_http_context.TokenService.hash_refresh_token(refresh_token)
    )

    assert refresh_record is not None

    auth_http_context.Clock.CurrentTime += timedelta(minutes=50)
    primeira_confirmacao = auth_http_context.Client.post(
        "/auth/session/confirm-activity",
        json={"RefreshToken": refresh_token},
    )
    session_after_first_confirmation = auth_http_context.SessionRepository.get_by_id(
        refresh_record.session_id
    )

    assert primeira_confirmacao.status_code == 200
    assert session_after_first_confirmation is not None

    auth_http_context.Clock.CurrentTime += timedelta(minutes=5)
    segunda_confirmacao = auth_http_context.Client.post(
        "/auth/session/confirm-activity",
        json={"RefreshToken": refresh_token},
    )
    session_after_block = auth_http_context.SessionRepository.get_by_id(refresh_record.session_id)

    _assert_rate_limited(segunda_confirmacao)
    assert session_after_block is not None
    assert session_after_block.expires_at == session_after_first_confirmation.expires_at
    assert session_after_block.confirmed_at == session_after_first_confirmation.confirmed_at


def test_auth_refresh_rate_limit_nao_exige_authorization(auth_http_context) -> None:
    _override_settings(
        auth_http_context,
        AuthSettings(refresh_rate_limit_max_requests=1),
    )
    login_data = auth_http_context.login()
    auth_http_context.Clock.CurrentTime += timedelta(minutes=10)

    response = auth_http_context.Client.post(
        "/auth/refresh",
        json={"RefreshToken": login_data["RefreshToken"]},
    )

    assert response.status_code == 200
