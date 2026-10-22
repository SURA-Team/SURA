from __future__ import annotations

import smtplib
from email.message import EmailMessage
from typing import Self

import pytest

from users_api.application.errors import DownloadEmailUnavailableError
from users_api.infrastructure.download_email_senders import SmtpDownloadEmailSender
from users_api.settings import load_users_settings


class FakeSmtp:
    def __init__(self, error: Exception | None = None) -> None:
        self.messages: list[EmailMessage] = []
        self.error = error

    def __enter__(self) -> Self:
        if self.error is not None:
            raise self.error
        return self

    def __exit__(self, *args) -> None:
        return None

    def send_message(self, message: EmailMessage) -> None:
        self.messages.append(message)


def _sender(smtp: FakeSmtp) -> SmtpDownloadEmailSender:
    return SmtpDownloadEmailSender(
        host="mailpit",
        port=1025,
        sender_address="no-reply@sura.local",
        download_url="https://sura.local/app",
        timeout_seconds=5,
        client_factory=lambda: smtp,
    )


def test_EmailLevaOLinkDeDownloadESemSegredo() -> None:
    smtp = FakeSmtp()

    _sender(smtp).send_download_email("nova@exemplo.com")

    [message] = smtp.messages
    assert (message["To"], message["From"]) == ("nova@exemplo.com", "no-reply@sura.local")
    body = message.get_content()
    assert "https://sura.local/app" in body
    assert "senha temporaria" in body.lower()


@pytest.mark.parametrize("error", [ConnectionRefusedError(), smtplib.SMTPException("recusado")])
def test_FalhaNoEnvioLevantaIndisponibilidade(error: Exception) -> None:
    with pytest.raises(DownloadEmailUnavailableError):
        _sender(FakeSmtp(error)).send_download_email("nova@exemplo.com")


def test_ConfiguracaoDoEnvio() -> None:
    settings = load_users_settings(
        {"EMAIL_SENDER_BACKEND": "SMTP", "SMTP_HOST": "mailpit", "APP_DOWNLOAD_URL": "https://x"}
    )

    assert (settings.email_sender_backend, settings.smtp_host, settings.app_download_url) == (
        "smtp",
        "mailpit",
        "https://x",
    )
    with pytest.raises(ValueError, match="EMAIL_SENDER_BACKEND"):
        load_users_settings({"EMAIL_SENDER_BACKEND": "outro"})
    with pytest.raises(ValueError, match="production"):
        load_users_settings({"SURA_ENV": "production"})
