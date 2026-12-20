from __future__ import annotations

import pytest

from auth_api.api import dependencies
from auth_api.infrastructure.email_senders import (
    NoOpPasswordResetEmailSender,
    SmtpPasswordResetEmailSender,
)
from auth_api.settings import AuthSettings


@pytest.mark.parametrize("sura_env", ["local", "test", "development"])
def test_BuildPasswordResetEmailSenderRetornaNoOpForaDeProducao(sura_env: str) -> None:
    sender = dependencies._build_password_reset_email_sender(AuthSettings(sura_env=sura_env))

    assert isinstance(sender, NoOpPasswordResetEmailSender)


def test_BuildPasswordResetEmailSenderBloqueiaNoOpEmProducao() -> None:
    with pytest.raises(ValueError, match="SURA_ENV=production"):
        dependencies._build_password_reset_email_sender(AuthSettings(sura_env="production"))


def test_BuildPasswordResetEmailSenderCriaSmtpQuandoBackendEhSmtp() -> None:
    settings = AuthSettings(
        password_reset_email_sender_backend="smtp",
        smtp_host="mailpit",
        smtp_port=1025,
        password_reset_email_from="no-reply@sura.local",
    )

    sender = dependencies._build_password_reset_email_sender(settings)

    assert isinstance(sender, SmtpPasswordResetEmailSender)


def test_BuildPasswordResetEmailSenderPermiteSmtpEmProducao() -> None:
    settings = AuthSettings(
        sura_env="production",
        password_reset_email_sender_backend="smtp",
        smtp_host="mailpit",
        smtp_port=1025,
        password_reset_email_from="no-reply@sura.local",
    )

    sender = dependencies._build_password_reset_email_sender(settings)

    assert isinstance(sender, SmtpPasswordResetEmailSender)


def test_BuildPasswordResetEmailSenderRejeitaBackendDesconhecido() -> None:
    settings = AuthSettings(password_reset_email_sender_backend="ses")

    with pytest.raises(ValueError, match="PASSWORD_RESET_EMAIL_SENDER_BACKEND"):
        dependencies._build_password_reset_email_sender(settings)


# E-mail unico do convite: mesmo backend e SMTP do reset, com o link de download
# (TASK-AUTH-041, ADR-026).


def test_BuildInvitationEmailSenderLevaOLinkDeDownload() -> None:
    from auth_api.infrastructure.email_senders import SmtpInvitationEmailSender

    settings = AuthSettings(
        password_reset_email_sender_backend="smtp",
        smtp_host="mailpit",
        smtp_port=1025,
        password_reset_email_from="no-reply@sura.local",
        app_download_url="https://sura.local/app",
    )

    sender = dependencies._build_invitation_email_sender(settings)

    assert isinstance(sender, SmtpInvitationEmailSender)


def test_BuildInvitationEmailSenderSemLinkNaoMontaOEnvio() -> None:
    settings = AuthSettings(
        password_reset_email_sender_backend="smtp",
        smtp_host="mailpit",
        password_reset_email_from="no-reply@sura.local",
    )

    with pytest.raises(ValueError, match="APP_DOWNLOAD_URL"):
        dependencies._build_invitation_email_sender(settings)


def test_BuildInvitationEmailSenderBloqueiaNoOpEmProducao() -> None:
    with pytest.raises(ValueError, match="SURA_ENV=production"):
        dependencies._build_invitation_email_sender(AuthSettings(sura_env="production"))
