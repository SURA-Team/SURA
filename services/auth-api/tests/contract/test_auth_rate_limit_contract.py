from __future__ import annotations

import hashlib
from datetime import timedelta

from sura_common.responses import build_error_response, build_success_response

from auth_api.api.dependencies import (
    get_auth_service,
    get_auth_settings,
    get_rate_limiter,
)
from auth_api.application.ports.login_lockout import LoginLockoutUnavailableError
from auth_api.domain.refresh_token import RefreshTokenStatus
from auth_api.domain.session import SessionStatus
from auth_api.settings import AuthSettings


class CountingAuthService:
    def __init__(self) -> None:
        self.RefreshCalls: list[str] = []
        self.PasswordResetCalls: list[str] = []
        self.ConfirmPasswordResetCalls: list[tuple[str, str]] = []
        self.VerifyPasswordCodeCalls: list[tuple[str, str]] = []

    def refresh(self, refresh_token: str, *, correlation_id: str | None = None):
        self.RefreshCalls.append(refresh_token)

        return build_error_response(
            code="AUTH_REFRESH_FAILED",
            message="refresh negado em teste",
        )

    def request_password_reset(self, email: str, *, correlation_id: str | None = None):
        self.PasswordResetCalls.append(email)

        return build_success_response(
            {
                "message": "Se o e-mail estiver cadastrado, enviaremos um codigo de verificacao."
            }
        )

    def verify_password_code(self, email: str, code: str, *, correlation_id: str | None = None):
        self.VerifyPasswordCodeCalls.append((email, code))

        return build_error_response(code="PASSWORD_CODE_INVALID", message="negado em teste")

    def confirm_password_reset(
        self,
        reset_token: str,
        new_password: str,
        *,
        correlation_id: str | None = None,
    ):
        self.ConfirmPasswordResetCalls.append((reset_token, new_password))

        return build_error_response(
            code="PASSWORD_RESET_TOKEN_INVALID",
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


def _clear_resend_interval(auth_http_context) -> None:
    """Libera so o intervalo de reenvio de 60 segundos, mantendo os demais contadores."""

    hits = auth_http_context.RateLimiter._hits_by_key
    for key in [key for key in hits if key.startswith("password_forgot_resend:")]:
        del hits[key]


def test_auth_login_retorna_429_e_nao_verifica_senha_apos_limite(auth_http_context) -> None:
    auth_http_context.PasswordService.VerificationResult = False

    responses = [
        auth_http_context.Client.post(
            "/api/v1/auth/login",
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
        "/api/v1/auth/login",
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
        "/api/v1/auth/refresh",
        json={"refreshToken": "refresh-token"},
    )

    _assert_rate_limit_unavailable(response)
    assert counting_service.RefreshCalls == []



def test_auth_password_forgot_falha_fechado_quando_rate_limiter_falha(auth_http_context) -> None:
    counting_service = CountingAuthService()
    auth_http_context.Client.app.dependency_overrides[get_auth_service] = lambda: counting_service
    auth_http_context.Client.app.dependency_overrides[get_rate_limiter] = lambda: FailingRateLimiter()

    response = auth_http_context.Client.post(
        "/api/v1/auth/password/forgot",
        json={"email": auth_http_context.User.email},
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
        auth_http_context.Client.post("/api/v1/auth/password/forgot", json={"email": email})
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
        "/api/v1/auth/password/forgot",
        json={"email": auth_http_context.User.email},
    )
    second_response = auth_http_context.Client.post(
        "/api/v1/auth/password/forgot",
        json={"email": auth_http_context.User.email},
    )

    assert first_response.status_code == 200
    _assert_rate_limited(second_response)
    assert len(auth_http_context.PasswordResetEmailSender.Emails) == 1
    assert (
        len(
            auth_http_context.PasswordResetRequestRepository.list_by_user(
                auth_http_context.User.user_id
            )
        )
        == 1
    )


def test_auth_password_forgot_limite_de_15_minutos_por_email(auth_http_context) -> None:
    # Cinco pedidos por e-mail em 15 minutos (`RNF-SEG-10`), alem do intervalo de reenvio.
    respostas = []
    for _ in range(6):
        _clear_resend_interval(auth_http_context)
        respostas.append(
            auth_http_context.Client.post(
                "/api/v1/auth/password/forgot",
                json={"email": "ninguem@example.com"},
            )
        )

    assert [r.status_code for r in respostas[:5]] == [200] * 5
    _assert_rate_limited(respostas[5])
    assert AuthSettings().password_forgot_rate_limit_window_seconds == 900


def test_auth_password_forgot_reenvio_usa_fingerprint_do_email(auth_http_context) -> None:
    primeira = auth_http_context.Client.post(
        "/api/v1/auth/password/forgot",
        json={"email": "alice@example.com"},
    )
    reenvio = auth_http_context.Client.post(
        "/api/v1/auth/password/forgot",
        json={"email": "  ALICE@EXAMPLE.COM  "},
    )
    fingerprint = hashlib.sha256(b"alice@example.com").hexdigest()

    assert primeira.status_code == 200
    _assert_rate_limited(reenvio)
    assert f"password_forgot_resend:{fingerprint}" in _rate_limiter_keys(auth_http_context)
    assert "alice@example.com" not in _rate_limiter_keys(auth_http_context)


def test_auth_password_forgot_rate_limit_nao_usa_email_em_claro_na_chave(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        "/api/v1/auth/password/forgot",
        json={"email": " ALICE@EXAMPLE.COM "},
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
        "/api/v1/auth/password/forgot",
        json={"email": "alice@example.com"},
    )
    _clear_resend_interval(auth_http_context)
    segunda_resposta = auth_http_context.Client.post(
        "/api/v1/auth/password/forgot",
        json={"email": "  ALICE@EXAMPLE.COM  "},
    )
    _clear_resend_interval(auth_http_context)
    terceira_resposta = auth_http_context.Client.post(
        "/api/v1/auth/password/forgot",
        json={"email": "Alice@Example.com"},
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
        auth_http_context.Client.post("/api/v1/auth/refresh", json={"refreshToken": token})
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
        "/api/v1/auth/refresh",
        json={"refreshToken": primeiro_login["refreshToken"]},
    )
    segundo_refresh = auth_http_context.Client.post(
        "/api/v1/auth/refresh",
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
        "/api/v1/auth/refresh",
        json={"refreshToken": login_data["refreshToken"]},
    )

    assert primeiro_refresh.status_code == 200

    auth_http_context.Clock.CurrentTime += timedelta(minutes=1)
    segundo_refresh = auth_http_context.Client.post(
        "/api/v1/auth/refresh",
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



def test_auth_refresh_rate_limit_nao_exige_authorization(auth_http_context) -> None:
    _override_settings(
        auth_http_context,
        AuthSettings(refresh_rate_limit_max_requests=1),
    )
    login_data = auth_http_context.login()
    auth_http_context.Clock.CurrentTime += timedelta(minutes=10)

    response = auth_http_context.Client.post(
        "/api/v1/auth/refresh",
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
        "/api/v1/auth/refresh",
        json={"refreshToken": "refresh-invalido-1"},
    )
    segunda_tentativa = auth_http_context.Client.post(
        "/api/v1/auth/refresh",
        json={"refreshToken": "refresh-invalido-2"},
    )

    assert primeira_tentativa.status_code == 401
    _assert_rate_limited(segunda_tentativa)

    me_response = auth_http_context.Client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {login_data['accessToken']}"},
    )
    health_response = auth_http_context.Client.get("/api/v1/health")
    logout_response = auth_http_context.Client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {login_data['accessToken']}"},
    )

    assert me_response.status_code == 200
    assert health_response.status_code == 200
    assert logout_response.status_code == 200


def test_auth_password_verify_code_rate_limit_por_ip_bloqueia_e_nao_chama_service(
    auth_http_context,
) -> None:
    # TASK-AUTH-027: limite por IP sobre e-mails diferentes, sem e-mail em claro na chave.
    _override_settings(
        auth_http_context,
        AuthSettings(password_verify_code_rate_limit_max_requests=2),
    )
    counting_service = CountingAuthService()
    auth_http_context.Client.app.dependency_overrides[get_auth_service] = lambda: counting_service
    emails = ["a@example.com", "b@example.com", "c@example.com"]

    responses = [
        auth_http_context.Client.post(
            "/api/v1/auth/password/verify-code",
            json={"email": email, "code": "123456"},
        )
        for email in emails
    ]

    assert [r.status_code for r in responses[:2]] == [400, 400]
    _assert_rate_limited(responses[2])
    assert len(counting_service.VerifyPasswordCodeCalls) == 2
    assert "a@example.com" not in _rate_limiter_keys(auth_http_context)
    assert "123456" not in _rate_limiter_keys(auth_http_context)


def test_auth_password_verify_code_limite_padrao_deixa_a_sexta_tentativa_chegar_ao_servico(
    auth_http_context,
) -> None:
    # A sexta tentativa precisa receber PASSWORD_CODE_ATTEMPTS_EXCEEDED, nao HTTP 429.
    counting_service = CountingAuthService()
    auth_http_context.Client.app.dependency_overrides[get_auth_service] = lambda: counting_service

    responses = [
        auth_http_context.Client.post(
            "/api/v1/auth/password/verify-code",
            json={"email": "alice@example.com", "code": "123456"},
        )
        for _ in range(6)
    ]

    assert [r.status_code for r in responses] == [400] * 6
    assert len(counting_service.VerifyPasswordCodeCalls) == 6


def test_auth_password_reset_falha_fechado_quando_rate_limiter_falha(
    auth_http_context,
) -> None:
    counting_service = CountingAuthService()
    auth_http_context.Client.app.dependency_overrides[get_auth_service] = lambda: counting_service
    auth_http_context.Client.app.dependency_overrides[get_rate_limiter] = lambda: FailingRateLimiter()

    response = auth_http_context.Client.post(
        "/api/v1/auth/password/reset",
        json={"resetToken": "qualquer-token", "newPassword": "NovaSenha@123"},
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
            "/api/v1/auth/password/reset",
            json={"resetToken": token, "newPassword": "NovaSenha@123"},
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

def test_auth_password_verify_code_falha_fechado_quando_rate_limiter_falha(
    auth_http_context,
) -> None:
    # US4-C2, FR-006 (SPEC-003, T034).
    counting_service = CountingAuthService()
    auth_http_context.Client.app.dependency_overrides[get_auth_service] = lambda: counting_service
    auth_http_context.Client.app.dependency_overrides[get_rate_limiter] = lambda: FailingRateLimiter()

    response = auth_http_context.Client.post(
        "/api/v1/auth/password/verify-code",
        json={"email": "alice@example.com", "code": "123456"},
    )

    _assert_rate_limit_unavailable(response)
    assert counting_service.VerifyPasswordCodeCalls == []


def test_auth_login_com_bloqueio_vencido_e_redis_fora_segue_503(
    auth_http_lockout_context,
) -> None:
    # Caso de borda da SPEC-003: o fim do bloqueio nao libera o login sem contagem (T034).
    context = auth_http_lockout_context
    context.PasswordService.VerificationResult = False
    for _ in range(5):
        context.Client.post(
            "/api/v1/auth/login",
            json={"email": context.User.email, "password": "errada", "deviceIdentifier": "d-1"},
        )
    context.PasswordService.VerificationResult = True
    context.Clock.CurrentTime += timedelta(seconds=301)
    chamadas_antes = context.PasswordService.VerificationCalls

    def reserve_indisponivel(fp: str):
        del fp
        raise LoginLockoutUnavailableError("redis fora do ar em teste")

    context.LoginLockout.reserve = reserve_indisponivel

    response = context.Client.post(
        "/api/v1/auth/login",
        json={"email": context.User.email, "password": "senha-segura", "deviceIdentifier": "d-1"},
    )

    _assert_rate_limit_unavailable(response)
    assert context.PasswordService.VerificationCalls == chamadas_antes
