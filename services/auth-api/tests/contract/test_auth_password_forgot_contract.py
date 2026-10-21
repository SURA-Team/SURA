from __future__ import annotations

import hashlib

from auth_api.application.auth_service import AUTH_PASSWORD_FORGOT_MESSAGE


def test_auth_password_forgot_email_existente_retorna_200_generico_sem_authorization(
    auth_http_context,
) -> None:
    response = auth_http_context.Client.post(
        "/api/v1/auth/password/forgot",
        json={"email": auth_http_context.User.email},
    )
    body = response.json()
    raw_token = auth_http_context.PasswordResetEmailSender.Emails[0].RawToken
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    reset_token = auth_http_context.PasswordResetTokenRepository.find_by_hash(token_hash)

    assert response.status_code == 200
    assert body == {
        "success": True,
        "data": {
            "message": AUTH_PASSWORD_FORGOT_MESSAGE,
        },
    }
    assert reset_token is not None
    assert reset_token.user_id == auth_http_context.User.user_id
    assert raw_token not in response.text
    assert token_hash not in response.text


def test_auth_password_forgot_email_inexistente_retorna_mesma_resposta_generica(
    auth_http_context,
) -> None:
    existing_response = auth_http_context.Client.post(
        "/api/v1/auth/password/forgot",
        json={"email": auth_http_context.User.email},
    )
    missing_response = auth_http_context.Client.post(
        "/api/v1/auth/password/forgot",
        json={"email": "nao-existe@example.com"},
    )

    assert existing_response.status_code == 200
    assert missing_response.status_code == 200
    assert missing_response.json() == existing_response.json()
    assert "nao-existe@example.com" not in missing_response.text


def test_auth_password_forgot_payload_invalido_retorna_validacao(auth_http_context) -> None:
    response = auth_http_context.Client.post("/api/v1/auth/password/forgot", json={})

    assert response.status_code == 400

    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_auth_password_forgot_email_com_formato_invalido_retorna_400(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        "/api/v1/auth/password/forgot",
        json={"email": "isto-nao-e-um-email"},
    )

    assert response.status_code == 400

    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert auth_http_context.PasswordResetEmailSender.Emails == []


def test_auth_password_forgot_email_acima_de_254_caracteres_retorna_400(auth_http_context) -> None:
    email_muito_longo = f"{'a' * 250}@example.com"
    assert len(email_muito_longo) > 254

    response = auth_http_context.Client.post(
        "/api/v1/auth/password/forgot",
        json={"email": email_muito_longo},
    )

    assert response.status_code == 400

    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert auth_http_context.PasswordResetEmailSender.Emails == []


def test_auth_password_forgot_normaliza_email_valido_antes_de_processar(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        "/api/v1/auth/password/forgot",
        json={"email": f"  {auth_http_context.User.email.upper()}  "},
    )

    assert response.status_code == 200
    assert len(auth_http_context.PasswordResetEmailSender.Emails) == 1
    assert auth_http_context.PasswordResetEmailSender.Emails[0].Email == auth_http_context.User.email


def test_auth_password_forgot_audita_eventos_sem_token_ou_hash(auth_http_context) -> None:
    response = auth_http_context.Client.post(
        "/api/v1/auth/password/forgot",
        json={"email": auth_http_context.User.email},
    )

    assert response.status_code == 200

    raw_token = auth_http_context.PasswordResetEmailSender.Emails[0].RawToken
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    serialized_metadata = repr(
        [event.metadata for event in auth_http_context.AuditRepository.list_events()]
    )

    assert raw_token not in serialized_metadata
    assert token_hash not in serialized_metadata
