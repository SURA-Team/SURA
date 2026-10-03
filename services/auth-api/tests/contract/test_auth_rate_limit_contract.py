from __future__ import annotations

import hashlib
from datetime import timedelta

from sura_common.responses import build_error_response, build_success_response

from auth_api.api.dependencies import (
    get_auth_service,
    get_auth_settings,
    get_rate_limiter,
)
from auth_api.domain.refresh_token import RefreshTokenStatus
from auth_api.domain.session import SessionStatus
from auth_api.settings import AuthSettings


class CountingAuthService:
    def __init__(self) -> None:
        self.RefreshCalls: list[str] = []
        self.ConfirmActivityCalls: list[str] = []
        self.PasswordResetCalls: list[str] = []
        self.ConfirmPasswordResetCalls: list[tuple[str, str]] = []

    def refresh(self, refresh_token: str):
        self.RefreshCalls.append(refresh_token)

        return build_error_response(
            code="AUTH_REFRESH_FAILED",
            message="refresh negado em teste",
        )

    def confirm_activity_with_refresh_token(self, refresh_token: str):
        self.ConfirmActivityCalls.append(refresh_token)

        return build_error_response(
            code="AUTH_CONFIRM_ACTIVITY_FAILED",
            message="confirmacao negada em teste",
        )

    def request_password_reset(self, email: str):
        self.PasswordResetCalls.append(email)

        return build_success_response(
            {
                "message": (
                    "Se o e-mail estiver cadastrado, enviaremos instrucoes "
                    "para redefinir a senha."
                )
            }
        )

    def confirm_password_reset(self, raw_token: str, new_password: str):
        self.ConfirmPasswordResetCalls.append((raw_token, new_password))

        return build_error_response(
            code="AUTH_PASSWORD_RESET_FAILED",
            message="negado em teste",
        )


class FailingRateLimiter:
    def hit(self, key: str, *, max_requests: int, window_seconds: int, current_time=None):
        del key, max_requests, window_seconds, current_time

        raise RuntimeError("redis indisponivel em teste")


def _override_settings(auth_http_context, settings: AuthSettings) -> None:
    auth_http_context.Client.app.dependency_overrides[get_auth_settings] = lambda: settings


def _assert_rate_limited(response) -> None:
    body = response.json()

    assert response.status_code == 429
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_RATE_LIMIT_EXCEEDED"
    assert body["error"]["message"] == "Muitas tentativas. Tente novamente mais tarde."


def _assert_rate_limit_unavailable(response) -> None:
    body = response.json()

    assert response.status_code == 503
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_RATE_LIMIT_UNAVAILABLE"
    assert body["error"]["message"] == "Nao foi possivel validar tentativas agora."


def _rate_limiter_keys(auth_http_context) -> str:
    return repr(auth_http_context.RateLimiter._hits_by_key)


def test_auth_login_retorna_429_e_nao_verifica_senha_apos_limite(auth_http_context) -> None:
    auth_http_context.PasswordService.VerificationResult = False

    responses = [
        auth_http_context.Client.post(
            "/auth/login",
            json={
                "email": auth_http_context.User.email,
                "password": "senha-incorreta",
                "deviceIdentifier": "dispositivo-teste",
            },
        )
        for _ in range(6)
    ]

    assert [response.status_code for response in responses[:5]] == [401, 401, 401, 401, 401]
    _assert_rate_limited(responses[5])
    assert auth_http_context.PasswordService.VerificationCalls == 5


def test_auth_login_falha_fechado_quando_rate_limiter_falha(auth_http_context) -> None:
    auth_http_context.Client.app.dependency_overrides[get_rate_limiter] = lambda: FailingRateLimiter()

    response = auth_http_context.Client.post(
        "/auth/login",
        json={
            "email": auth_http_context.User.email,
            "password": "senha-segura",
            "deviceIdentifier": "dispositivo-teste",
        },
    )

    _assert_rate_limit_unavailable(response)
    assert auth_http_context.PasswordService.VerificationCalls == 0


def test_auth_refresh_falha_fechado_quando_rate_limiter_falha(auth_http_context) -> None:
    counting_service = CountingAuthService()
    auth_http_context.Client.app.dependency_overrides[get_auth_service] = lambda: counting_service
    auth_http_context.Client.app.dependency_overrides[get_rate_limiter] = lambda: FailingRateLimiter()

    response = auth_http_context.Client.post(
        "/auth/refresh",
        json={"refreshToken": "refresh-token"},
    )

    _assert_rate_limit_unavailable(response)
    assert counting_service.RefreshCalls == []


def test_auth_confirm_activity_falha_fechado_quando_rate_limiter_falha(
    auth_http_context,
) -> None:
    counting_service = CountingAuthService()
    auth_http_context.Client.app.dependency_overrides[get_auth_service] = lambda: counting_service
    auth_http_context.Client.app.dependency_overrides[get_rate_limiter] = lambda: FailingRateLimiter()

    response = auth_http_context.Client.post(
        "/auth/session/confirm-activity",
        json={"RefreshToken": "refresh-token"},
    )

    _assert_rate_limit_unavailable(response)
    assert counting_service.ConfirmActivityCalls == []


def test_auth_password_forgot_falha_fechado_quando_rate_limiter_falha(auth_http_context) -> None:
    counting_service = CountingAuthService()
    auth_http_context.Client.app.dependency_overrides[get_auth_service] = lambda: counting_service
    auth_http_context.Client.app.dependency_overrides[get_rate_limiter] = lambda: FailingRateLimiter()

    response = auth_http_context.Client.post(
        "/auth/password/forgot",
        json={"Email": auth_http_context.User.email},
    )

    _assert_rate_limit_unavailable(response)
    assert counting_service.PasswordResetCalls == []
    assert auth_http_context.PasswordResetEmailSender.Emails == []


def test_auth_password_forgot_rate_limit_por_ip_bloqueia_e_nao_chama_service(
    auth_http_context,
) -> None:
    _override_settings(
        auth_http_context,
        AuthSettings(password_forgot_rate_limit_max_requests=2),
    )
    counting_service = CountingAuthService()
    auth_http_context.Client.app.dependency_overrides[get_auth_service] = lambda: counting_service
    emails = [
        "alice-1@example.com",
        "alice-2@example.com",
        "alice-3@example.com",
    ]

    responses = [
        auth_http_context.Client.post("/auth/password/forgot", json={"Email": email})
        for email in emails
    ]

    assert [response.status_code for response in responses[:2]] == [200, 200]
    _assert_rate_limited(responses[2])
    assert counting_service.PasswordResetCalls == emails[:2]


def test_auth_password_forgot_rate_limit_bloqueado_nao_cria_token(auth_http_context) -> None:
    _override_settings(
        auth_http_context,
        AuthSettings(password_forgot_rate_limit_max_requests=1),
    )

    first_response = auth_http_context.Client.post(
        "/auth/password/forgot",
        json={"Email": auth_http_context.User.email},
    )
    second_response = auth_http_context.Client.post(
        "/auth/password/forgot",
        json={"Email": auth_http_context.User.email},
    )

    assert first_response.status_code == 200
    _assert_rate_limited(second_response)
    assert len(auth_http_context.PasswordResetEmailSender.Emails) == 1

    raw_token = auth_http_context.PasswordResetEmailSender.Emails[0].RawToken
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

    assert auth_http_context.PasswordResetTokenRepository.find_by_hash(token_hash) is not None


def test_auth_password_forgot_rate_limit_nao_usa_email_em_claro_na_chave(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        "/auth/password/forgot",
        json={"Email": " ALICE@EXAMPLE.COM "},
    )
    keys = _rate_limiter_keys(auth_http_context)
    normalized_email = "alice@example.com"
    fingerprint = hashlib.sha256(normalized_email.encode("utf-8")).hexdigest()

    assert response.status_code == 200
    assert f"password_forgot_email:{fingerprint}" in keys
    assert "alice@example.com" not in keys
    assert "ALICE@EXAMPLE.COM" not in keys


def test_auth_password_forgot_rate_limit_usa_fingerprint_estavel_por_email_normalizado(
    auth_http_context,
) -> None:
    _override_settings(
        auth_http_context,
        AuthSettings(password_forgot_rate_limit_max_requests=2),
    )

    primeira_resposta = auth_http_context.Client.post(
        "/auth/password/forgot",
        json={"Email": "alice@example.com"},
    )
    segunda_resposta = auth_http_context.Client.post(
        "/auth/password/forgot",
        json={"Email": "  ALICE@EXAMPLE.COM  "},
    )
    terceira_resposta = auth_http_context.Client.post(
        "/auth/password/forgot",
        json={"Email": "Alice@Example.com"},
    )

    assert primeira_resposta.status_code == 200
    assert segunda_resposta.status_code == 200
    _assert_rate_limited(terceira_resposta)


def test_auth_refresh_rate_limit_grosso_por_ip_bloqueia_tokens_diferentes_e_nao_chama_service(
    auth_http_context,
) -> None:
    _override_settings(
        auth_http_context,
        AuthSettings(
            refresh_ip_rate_limit_max_requests=2,
            refresh_rate_limit_max_requests=10,
        ),
    )
    counting_service = CountingAuthService()
    auth_http_context.Client.app.dependency_overrides[get_auth_service] = lambda: counting_service
    tokens = [
        "refresh-token-diferente-1",
        "refresh-token-diferente-2",
        "refresh-token-diferente-3",
    ]

    responses = [
        auth_http_context.Client.post("/auth/refresh", json={"refreshToken": token})
        for token in tokens
    ]

    assert [response.status_code for response in responses[:2]] == [401, 401]
    _assert_rate_limited(responses[2])
    assert counting_service.RefreshCalls == tokens[:2]

    keys = _rate_limiter_keys(auth_http_context)

    for token in tokens:
        assert token not in keys
        assert token not in responses[2].text


def test_auth_refresh_rate_limit_grosso_por_ip_nao_rotaciona_refresh_token_bloqueado(
    auth_http_context,
) -> None:
    _override_settings(
        auth_http_context,
        AuthSettings(
            refresh_ip_rate_limit_max_requests=1,
            refresh_rate_limit_max_requests=10,
        ),
    )
    primeiro_login = auth_http_context.login()
    segundo_login = auth_http_context.login()
    segundo_refresh_hash = auth_http_context.TokenService.hash_refresh_token(
        segundo_login["refreshToken"]
    )
    segundo_refresh_before = auth_http_context.RefreshTokenRepository.find_by_hash(
        segundo_refresh_hash
    )

    assert segundo_refresh_before is not None
    assert segundo_refresh_before.status == RefreshTokenStatus.ACTIVE

    auth_http_context.Clock.CurrentTime += timedelta(minutes=10)
    primeiro_refresh = auth_http_context.Client.post(
        "/auth/refresh",
        json={"refreshToken": primeiro_login["refreshToken"]},
    )
    segundo_refresh = auth_http_context.Client.post(
        "/auth/refresh",
        json={"refreshToken": segundo_login["refreshToken"]},
    )
    segundo_refresh_after = auth_http_context.RefreshTokenRepository.find_by_hash(
        segundo_refresh_hash
    )

    assert primeiro_refresh.status_code == 200
    _assert_rate_limited(segundo_refresh)
    assert segundo_refresh_after is not None
    assert segundo_refresh_after.status == RefreshTokenStatus.ACTIVE
    assert segundo_refresh_after.replaced_by_token_id is None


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
        json={"refreshToken": login_data["refreshToken"]},
    )

    assert primeiro_refresh.status_code == 200

    auth_http_context.Clock.CurrentTime += timedelta(minutes=1)
    segundo_refresh = auth_http_context.Client.post(
        "/auth/refresh",
        json={"refreshToken": login_data["refreshToken"]},
    )
    refresh_antigo = auth_http_context.RefreshTokenRepository.find_by_hash(
        auth_http_context.TokenService.hash_refresh_token(login_data["refreshToken"])
    )

    assert refresh_antigo is not None

    session = auth_http_context.SessionRepository.get_by_id(refresh_antigo.session_id)

    _assert_rate_limited(segundo_refresh)
    assert refresh_antigo.status == RefreshTokenStatus.ROTATED
    assert session is not None
    assert session.status == SessionStatus.ACTIVE


def test_auth_confirm_activity_rate_limit_grosso_por_ip_bloqueia_tokens_diferentes_e_nao_chama_service(
    auth_http_context,
) -> None:
    _override_settings(
        auth_http_context,
        AuthSettings(
            confirm_activity_ip_rate_limit_max_requests=2,
            confirm_activity_rate_limit_max_requests=10,
        ),
    )
    counting_service = CountingAuthService()
    auth_http_context.Client.app.dependency_overrides[get_auth_service] = lambda: counting_service
    tokens = [
        "confirm-token-diferente-1",
        "confirm-token-diferente-2",
        "confirm-token-diferente-3",
    ]

    responses = [
        auth_http_context.Client.post(
            "/auth/session/confirm-activity",
            json={"RefreshToken": token},
        )
        for token in tokens
    ]

    assert [response.status_code for response in responses[:2]] == [401, 401]
    _assert_rate_limited(responses[2])
    assert counting_service.ConfirmActivityCalls == tokens[:2]

    keys = _rate_limiter_keys(auth_http_context)

    for token in tokens:
        assert token not in keys
        assert token not in responses[2].text


def test_auth_confirm_activity_rate_limit_grosso_por_ip_nao_estende_sessao_bloqueada(
    auth_http_context,
) -> None:
    _override_settings(
        auth_http_context,
        AuthSettings(
            confirm_activity_ip_rate_limit_max_requests=1,
            confirm_activity_rate_limit_max_requests=10,
        ),
    )
    primeiro_login = auth_http_context.login()
    segundo_login = auth_http_context.login()
    segundo_refresh_record = auth_http_context.RefreshTokenRepository.find_by_hash(
        auth_http_context.TokenService.hash_refresh_token(segundo_login["refreshToken"])
    )

    assert segundo_refresh_record is not None

    segunda_sessao_before = auth_http_context.SessionRepository.get_by_id(
        segundo_refresh_record.session_id
    )

    assert segunda_sessao_before is not None

    auth_http_context.Clock.CurrentTime += timedelta(minutes=50)
    primeira_confirmacao = auth_http_context.Client.post(
        "/auth/session/confirm-activity",
        json={"RefreshToken": primeiro_login["refreshToken"]},
    )
    segunda_confirmacao = auth_http_context.Client.post(
        "/auth/session/confirm-activity",
        json={"RefreshToken": segundo_login["refreshToken"]},
    )
    segunda_sessao_after = auth_http_context.SessionRepository.get_by_id(
        segundo_refresh_record.session_id
    )
    segundo_refresh_after = auth_http_context.RefreshTokenRepository.find_by_hash(
        auth_http_context.TokenService.hash_refresh_token(segundo_login["refreshToken"])
    )

    assert primeira_confirmacao.status_code == 200
    _assert_rate_limited(segunda_confirmacao)
    assert segunda_sessao_after is not None
    assert segunda_sessao_after.expires_at == segunda_sessao_before.expires_at
    assert segunda_sessao_after.confirmed_at == segunda_sessao_before.confirmed_at
    assert segundo_refresh_after is not None
    assert segundo_refresh_after.status == RefreshTokenStatus.ACTIVE
    assert segundo_refresh_after.replaced_by_token_id is None


def test_auth_confirm_activity_retorna_429_e_nao_estende_sessao_quando_bloqueado(
    auth_http_context,
) -> None:
    _override_settings(
        auth_http_context,
        AuthSettings(confirm_activity_rate_limit_max_requests=1),
    )
    login_data = auth_http_context.login()
    refresh_token = login_data["refreshToken"]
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
        json={"refreshToken": login_data["refreshToken"]},
    )

    assert response.status_code == 200


def test_rate_limit_de_refresh_nao_afeta_auth_me_logout_ou_health(auth_http_context) -> None:
    _override_settings(
        auth_http_context,
        AuthSettings(refresh_ip_rate_limit_max_requests=1),
    )
    login_data = auth_http_context.login()
    primeira_tentativa = auth_http_context.Client.post(
        "/auth/refresh",
        json={"refreshToken": "refresh-invalido-1"},
    )
    segunda_tentativa = auth_http_context.Client.post(
        "/auth/refresh",
        json={"refreshToken": "refresh-invalido-2"},
    )

    assert primeira_tentativa.status_code == 401
    _assert_rate_limited(segunda_tentativa)

    me_response = auth_http_context.Client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {login_data['accessToken']}"},
    )
    health_response = auth_http_context.Client.get("/health")
    logout_response = auth_http_context.Client.post(
        "/auth/logout",
        headers={"Authorization": f"Bearer {login_data['accessToken']}"},
    )

    assert me_response.status_code == 200
    assert health_response.status_code == 200
    assert logout_response.status_code == 200


def test_auth_password_reset_falha_fechado_quando_rate_limiter_falha(
    auth_http_context,
) -> None:
    counting_service = CountingAuthService()
    auth_http_context.Client.app.dependency_overrides[get_auth_service] = lambda: counting_service
    auth_http_context.Client.app.dependency_overrides[get_rate_limiter] = lambda: FailingRateLimiter()

    response = auth_http_context.Client.post(
        "/auth/password/reset",
        json={"ResetToken": "qualquer-token", "NewPassword": "NovaSenha@123"},
    )

    _assert_rate_limit_unavailable(response)
    assert counting_service.ConfirmPasswordResetCalls == []


def test_auth_password_reset_rate_limit_por_ip_bloqueia_e_nao_chama_service(
    auth_http_context,
) -> None:
    _override_settings(
        auth_http_context,
        AuthSettings(password_reset_rate_limit_max_requests=2),
    )
    counting_service = CountingAuthService()
    auth_http_context.Client.app.dependency_overrides[get_auth_service] = lambda: counting_service
    tokens = ["token-a", "token-b", "token-c"]

    responses = [
        auth_http_context.Client.post(
            "/auth/password/reset",
            json={"ResetToken": token, "NewPassword": "NovaSenha@123"},
        )
        for token in tokens
    ]

    assert [r.status_code for r in responses[:2]] == [400, 400]
    _assert_rate_limited(responses[2])
    assert len(counting_service.ConfirmPasswordResetCalls) == 2

    keys = _rate_limiter_keys(auth_http_context)
    for token in tokens:
        assert token not in keys
        assert token not in responses[2].text
