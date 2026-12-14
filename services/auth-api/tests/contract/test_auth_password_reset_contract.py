from __future__ import annotations

from dataclasses import asdict
from datetime import timedelta

import pytest

from auth_api.api.dependencies import get_auth_settings, get_rate_limiter
from auth_api.application.auth_service import (
    AUTH_PASSWORD_RESET_MESSAGE,
    PASSWORD_RESET_TOKEN_ALREADY_USED_CODE,
    PASSWORD_RESET_TOKEN_EXPIRED_CODE,
    PASSWORD_RESET_TOKEN_INVALID_CODE,
)
from auth_api.settings import AuthSettings


def _forgot_and_get_raw_token(auth_http_context) -> str:
    """`resetToken` obtido pelas etapas 1 e 2 (TASK-AUTH-027)."""

    return auth_http_context.obtain_reset_token()


class FailingRateLimiter:
    def hit(self, key: str, *, max_requests: int, window_seconds: int, current_time=None):
        del key, max_requests, window_seconds, current_time
        raise RuntimeError("redis indisponivel em teste")


def test_auth_password_reset_com_token_valido_retorna_200(auth_http_context) -> None:
    raw_token = _forgot_and_get_raw_token(auth_http_context)

    response = auth_http_context.Client.post(
        "/api/v1/auth/password/reset",
        json={"resetToken": raw_token, "newPassword": "NovaSenha@123"},
    )
    body = response.json()

    assert response.status_code == 200
    assert body["success"] is True
    assert body["data"]["message"] == AUTH_PASSWORD_RESET_MESSAGE


def test_auth_password_reset_nao_exige_authorization(auth_http_context) -> None:
    raw_token = _forgot_and_get_raw_token(auth_http_context)

    response = auth_http_context.Client.post(
        "/api/v1/auth/password/reset",
        json={"resetToken": raw_token, "newPassword": "NovaSenha@123"},
    )

    assert response.status_code == 200


def test_auth_password_reset_payload_invalido_retorna_400(auth_http_context) -> None:
    response = auth_http_context.Client.post("/api/v1/auth/password/reset", json={})

    assert response.status_code == 400

    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_auth_password_reset_senha_curta_retorna_400(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        "/api/v1/auth/password/reset",
        json={"resetToken": "qualquer-token", "newPassword": "curta"},
    )

    assert response.status_code == 400

    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_auth_password_reset_senha_muito_longa_retorna_400(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        "/api/v1/auth/password/reset",
        json={"resetToken": "qualquer-token", "newPassword": "a" * 129},
    )

    assert response.status_code == 400

    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_auth_password_reset_token_muito_longo_retorna_400(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        "/api/v1/auth/password/reset",
        json={"resetToken": "a" * 257, "newPassword": "NovaSenha@123"},
    )

    assert response.status_code == 400

    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_auth_password_reset_token_invalido_retorna_erro_seguro(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        "/api/v1/auth/password/reset",
        json={"resetToken": "token-invalido-inexistente", "newPassword": "NovaSenha@123"},
    )
    body = response.json()

    assert response.status_code == 400
    assert body["success"] is False
    assert body["error"]["code"] == PASSWORD_RESET_TOKEN_INVALID_CODE


def test_auth_password_reset_token_usado_duas_vezes_recusa_a_segunda(auth_http_context) -> None:
    # TASK-AUTH-027: o `resetToken` e de uso unico (ADR-014).
    raw_token = _forgot_and_get_raw_token(auth_http_context)

    primeira = _post_reset(auth_http_context, "NovaSenha@123", raw_token)
    segunda = _post_reset(auth_http_context, "OutraSenha@456", raw_token)

    assert primeira.status_code == 200
    assert segunda.status_code == 400
    assert segunda.json()["error"]["code"] == PASSWORD_RESET_TOKEN_ALREADY_USED_CODE


def test_auth_password_reset_token_expirado_retorna_codigo_proprio(auth_http_context) -> None:
    raw_token = _forgot_and_get_raw_token(auth_http_context)
    auth_http_context.Clock.CurrentTime += timedelta(seconds=600)

    response = _post_reset(auth_http_context, "NovaSenha@123", raw_token)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == PASSWORD_RESET_TOKEN_EXPIRED_CODE


def test_auth_password_reset_token_vale_ate_dez_minutos(auth_http_context) -> None:
    raw_token = _forgot_and_get_raw_token(auth_http_context)
    auth_http_context.Clock.CurrentTime += timedelta(seconds=599)

    response = _post_reset(auth_http_context, "NovaSenha@123", raw_token)

    assert response.status_code == 200


def test_auth_password_reset_novo_codigo_revoga_token_ja_emitido(auth_http_context) -> None:
    raw_token = _forgot_and_get_raw_token(auth_http_context)
    auth_http_context.Clock.CurrentTime += timedelta(seconds=60)
    auth_http_context.RateLimiter.clear()
    auth_http_context.request_reset_code()

    response = _post_reset(auth_http_context, "NovaSenha@123", raw_token)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == PASSWORD_RESET_TOKEN_ALREADY_USED_CODE


def test_auth_password_reset_codigo_no_lugar_do_token_e_invalido(auth_http_context) -> None:
    code = auth_http_context.request_reset_code()

    response = _post_reset(auth_http_context, "NovaSenha@123", code)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == PASSWORD_RESET_TOKEN_INVALID_CODE


def test_auth_password_reset_resposta_nao_contem_token_bruto(auth_http_context) -> None:
    raw_token = _forgot_and_get_raw_token(auth_http_context)

    response = auth_http_context.Client.post(
        "/api/v1/auth/password/reset",
        json={"resetToken": raw_token, "newPassword": "NovaSenha@123"},
    )

    assert raw_token not in response.text


def test_auth_password_reset_resposta_nao_contem_token_hash(auth_http_context) -> None:
    raw_token = _forgot_and_get_raw_token(auth_http_context)
    (reset_request,) = auth_http_context.PasswordResetRequestRepository.list_by_user(
        auth_http_context.User.user_id
    )

    response = auth_http_context.Client.post(
        "/api/v1/auth/password/reset",
        json={"resetToken": raw_token, "newPassword": "NovaSenha@123"},
    )

    assert reset_request.reset_token_hash is not None
    assert reset_request.reset_token_hash not in response.text
    assert reset_request.code_hash not in response.text


def test_auth_password_reset_rate_limit_por_ip(auth_http_context) -> None:
    auth_http_context.Client.app.dependency_overrides[get_auth_settings] = lambda: AuthSettings(
        password_reset_rate_limit_max_requests=2,
    )
    tokens = ["token-a", "token-b", "token-c"]

    responses = [
        auth_http_context.Client.post(
            "/api/v1/auth/password/reset",
            json={"resetToken": token, "newPassword": "NovaSenha@123"},
        )
        for token in tokens
    ]

    assert responses[0].status_code in {200, 400}
    assert responses[1].status_code in {200, 400}
    assert responses[2].status_code == 429
    body = responses[2].json()
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_RATE_LIMIT_EXCEEDED"


def test_auth_password_reset_rate_limit_por_fingerprint_do_token(auth_http_context) -> None:
    auth_http_context.Client.app.dependency_overrides[get_auth_settings] = lambda: AuthSettings(
        password_reset_rate_limit_max_requests=1,
        password_reset_rate_limit_window_seconds=300,
    )
    raw_token = _forgot_and_get_raw_token(auth_http_context)

    primeira = auth_http_context.Client.post(
        "/api/v1/auth/password/reset",
        json={"resetToken": raw_token, "newPassword": "NovaSenha@123"},
    )
    segunda = auth_http_context.Client.post(
        "/api/v1/auth/password/reset",
        json={"resetToken": raw_token, "newPassword": "NovaSenha@123"},
    )

    assert primeira.status_code in {200, 400}
    assert segunda.status_code == 429
    body = segunda.json()
    assert body["error"]["code"] == "AUTH_RATE_LIMIT_EXCEEDED"
    assert raw_token not in segunda.text


def test_auth_password_reset_falha_do_rate_limiter_retorna_503_e_nao_executa_reset(
    auth_http_context,
) -> None:
    auth_http_context.Client.app.dependency_overrides[get_rate_limiter] = (
        lambda: FailingRateLimiter()
    )
    raw_token = "qualquer-token"
    requests_before = auth_http_context.PasswordResetRequestRepository.list_by_user(
        auth_http_context.User.user_id
    )

    response = auth_http_context.Client.post(
        "/api/v1/auth/password/reset",
        json={"resetToken": raw_token, "newPassword": "NovaSenha@123"},
    )
    body = response.json()

    assert response.status_code == 503
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_RATE_LIMIT_UNAVAILABLE"
    requests_after = auth_http_context.PasswordResetRequestRepository.list_by_user(
        auth_http_context.User.user_id
    )
    assert requests_after == requests_before


def _post_reset(auth_http_context, new_password: str, reset_token: str = "qualquer-token"):
    return auth_http_context.Client.post(
        "/api/v1/auth/password/reset",
        json={"resetToken": reset_token, "newPassword": new_password},
    )


@pytest.mark.parametrize(
    ("password", "regra"),
    [
        ("Aa1!aaa", "8 caracteres"),
        ("NovaSenha1", "simbolo"),
        ("novasenha@1", "maiuscula"),
        ("NOVASENHA@1", "minuscula"),
        ("NovaSenha@", "numero"),
    ],
    ids=["sete-caracteres", "sem-simbolo", "sem-maiuscula", "sem-minuscula", "sem-numero"],
)
def test_auth_password_reset_indica_a_regra_nao_atendida(
    auth_http_context, caplog, password: str, regra: str
) -> None:
    # TASK-AUTH-017: a resposta indica a regra sem devolver a senha (ADR-006, ADR-011).
    response = _post_reset(auth_http_context, password)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": "newPassword"}
    assert regra in response.json()["error"]["message"]
    assert password not in response.text
    assert password not in caplog.text
    assert password not in repr(auth_http_context.AuditRepository.list_events())


def test_auth_password_reset_aceita_72_bytes_utf8(auth_http_context) -> None:
    raw_token = _forgot_and_get_raw_token(auth_http_context)
    password = "A" * 65 + "a1!" + "🦊"
    assert len(password.encode("utf-8")) == 72

    response = _post_reset(auth_http_context, password, raw_token)

    assert response.status_code == 200


@pytest.mark.parametrize(
    "password",
    ["A" * 70 + "a1!", "A" * 66 + "a1!" + "🦊"],
    ids=["um-byte", "multiplos-bytes"],
)
def test_auth_password_reset_rejeita_73_bytes_sem_expor_senha(
    auth_http_context, password: str
) -> None:
    assert len(password.encode("utf-8")) == 73

    response = _post_reset(auth_http_context, password)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "72 bytes" in response.json()["error"]["message"]
    assert password not in response.text


def test_auth_password_reset_valido_nao_expoe_senha(
    auth_http_context, caplog
) -> None:
    raw_token = _forgot_and_get_raw_token(auth_http_context)
    password = "NovaSenha@123"
    caplog.clear()

    response = _post_reset(auth_http_context, password, raw_token)

    assert response.status_code == 200
    assert password not in response.text
    assert password not in caplog.text
    for event in auth_http_context.AuditRepository.list_events():
        assert password not in repr(asdict(event))


def test_auth_password_reset_do_reativado_invalida_a_temporaria(reactivated_http_context) -> None:
    """SPEC-016, cenario 1.4: a nova senha entra sem troca obrigatoria, e a temporaria nao entra."""
    reset_token = reactivated_http_context.obtain_reset_token()

    response = reactivated_http_context.reset(reset_token, "NovaSenha@123")

    assert response.status_code == 200
    temporary = reactivated_http_context.login(reactivated_http_context.TemporaryPassword)
    assert temporary.status_code == 401
    assert temporary.json()["error"]["code"] == "AUTH_LOGIN_FAILED"
    login = reactivated_http_context.login("NovaSenha@123")
    assert login.status_code == 200
    assert login.json()["data"]["passwordChangeRequired"] is False


def test_auth_password_reset_do_convidado_com_senha_definitiva_conclui(
    reactivated_http_context,
) -> None:
    """SPEC-016, D5: quem ja trocou a senha temporaria redefine, ainda `invited`."""
    reactivated_http_context.set_status("invited")
    reactivated_http_context.set_definitive_password("Primeira#2026")

    response = reactivated_http_context.reset(
        reactivated_http_context.obtain_reset_token(), "NovaSenha@123"
    )

    assert response.status_code == 200
    assert reactivated_http_context.login("Primeira#2026").status_code == 401
    assert reactivated_http_context.login("NovaSenha@123").status_code == 200


def test_auth_password_reset_do_convidado_e_recusado(reactivated_http_context) -> None:
    """SPEC-016, cenario 1.4: sem senha definitiva, o convidado nao conclui, mesmo com um token."""
    reset_token = reactivated_http_context.obtain_reset_token()
    reactivated_http_context.set_status("invited")

    response = reactivated_http_context.reset(reset_token, "NovaSenha@123")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == PASSWORD_RESET_TOKEN_INVALID_CODE
