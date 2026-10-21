from __future__ import annotations

from email.message import EmailMessage
from typing import Self

from auth_api.application.temporary_password_generator import (
    generate_temporary_password,
)
from auth_api.infrastructure.email_senders import SmtpFirstAccessEmailSender, SmtpMailer


class FakeSmtp:
    def __init__(self) -> None:
        self.messages: list[EmailMessage] = []

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args) -> None:
        return None

    def send_message(self, message: EmailMessage) -> None:
        self.messages.append(message)


def test_EmailDePrimeiroAcessoLevaASenhaNoTextoENoHtml() -> None:
    smtp = FakeSmtp()
    sender = SmtpFirstAccessEmailSender(
        mailer=SmtpMailer(host="mailpit", port=1025, timeout_seconds=5, client_factory=lambda: smtp),
        sender_address="nao-responda@sura.local",
    )

    sender.send_first_access_email(email="carla.dias@exemplo.com", temporary_password="Ab3#Ab3#Ab3#Ab3#")

    [message] = smtp.messages
    assert message["Subject"] == "Primeiro acesso - SURA"
    assert message["To"] == "carla.dias@exemplo.com"
    assert message["From"] == "nao-responda@sura.local"
    text = message.get_body(preferencelist=("plain",)).get_content()
    html = message.get_body(preferencelist=("html",)).get_content()
    assert "Ab3#Ab3#Ab3#Ab3#" in text
    assert "Ab3#Ab3#Ab3#Ab3#" in html
    assert "24 horas" in text


def test_GeradorNaoRepeteSenhas() -> None:
    assert len({generate_temporary_password() for _ in range(200)}) == 200
