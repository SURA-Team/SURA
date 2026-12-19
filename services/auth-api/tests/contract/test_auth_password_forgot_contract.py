from __future__ import annotations

import pytest

from auth_api.application.auth_service import AUTH_PASSWORD_FORGOT_MESSAGE


def test_auth_password_forgot_email_existente_retorna_200_generico_sem_authorization(
    auth_http_context,
) -> None:
    response = auth_http_context.Client.post(
        "/api/v1/auth/password/forgot",
        json={"email": auth_http_context.User.email},
    )
    body = response.json()
    code = auth_http_context.PasswordResetEmailSender.Emails[0].Code
    (reset_request,) = auth_http_context.PasswordResetRequestRepository.list_by_user(
        auth_http_context.User.user_id
    )

    assert response.status_code == 200
    assert body == {
        "success": True,
        "data": {
            "message": AUTH_PASSWORD_FORGOT_MESSAGE,
        },
    }
    assert reset_request.code_hash != code
    assert len(reset_request.code_hash) == 64
    assert code not in response.text
    assert reset_request.code_hash not in response.text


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

    code = auth_http_context.PasswordResetEmailSender.Emails[0].Code
    (reset_request,) = auth_http_context.PasswordResetRequestRepository.list_by_user(
        auth_http_context.User.user_id
    )
    serialized_metadata = repr(
        [event.metadata for event in auth_http_context.AuditRepository.list_events()]
    )

    assert code not in serialized_metadata
    assert reset_request.code_hash not in serialized_metadata


def test_auth_password_forgot_do_reativado_envia_o_codigo(reactivated_http_context) -> None:
    """SPEC-016, cenario 1.4: o reativado redefine sem senha definitiva, com a temporaria vencida."""
    reactivated_http_context.expire_temporary_password()

    response = reactivated_http_context.forgot()

    assert response.status_code == 200
    [email] = reactivated_http_context.PasswordResetEmailSender.Emails
    assert email.Email == reactivated_http_context.Email


@pytest.mark.parametrize("status", ["invited", "invitation_expired"])
def test_auth_password_forgot_do_convidado_responde_como_conta_inexistente(
    reactivated_http_context, status: str
) -> None:
    """SPEC-016, cenario 1.4: recusado em silencio, sem revelar se a conta existe (RNF-SEG-07)."""
    reactivated_http_context.set_status(status)

    invited = reactivated_http_context.forgot()
    missing = reactivated_http_context.forgot("ninguem@example.com")

    assert (invited.status_code, invited.json()) == (missing.status_code, missing.json())
    assert invited.status_code == 200
    assert reactivated_http_context.PasswordResetEmailSender.Emails == []
    verify = reactivated_http_context.verify("123456")
    missing_verify = reactivated_http_context.verify("123456", email="ninguem@example.com")
    assert (verify.status_code, verify.json()) == (missing_verify.status_code, missing_verify.json())
    assert verify.json()["error"]["code"] == "PASSWORD_CODE_INVALID"


def test_auth_password_forgot_do_convidado_com_senha_definitiva_envia_o_codigo(
    reactivated_http_context,
) -> None:
    """SPEC-016, D5: quem ja trocou a senha redefine, com a mesma resposta de uma conta inexistente."""
    reactivated_http_context.set_status("invited")
    reactivated_http_context.set_definitive_password("Primeira#2026")

    forgot = reactivated_http_context.forgot()
    missing = reactivated_http_context.forgot("ninguem@example.com")

    assert (forgot.status_code, forgot.json()) == (missing.status_code, missing.json())
    [email] = reactivated_http_context.PasswordResetEmailSender.Emails
    assert email.Email == reactivated_http_context.Email
