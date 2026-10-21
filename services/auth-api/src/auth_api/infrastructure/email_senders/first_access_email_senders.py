"""Envio do e-mail de primeiro acesso: SMTP (Mailpit local) e no-op (ADR-026)."""

from __future__ import annotations

from email.message import EmailMessage

from auth_api.infrastructure.email_senders.first_access_email_templates import (
    render_first_access_email_html,
    render_first_access_email_text,
)
from auth_api.infrastructure.email_senders.smtp_mailer import SmtpMailer


class SmtpFirstAccessEmailSender:
    """Monta e envia o e-mail com a senha temporaria, pelo mesmo SMTP do reset."""

    def __init__(self, *, mailer: SmtpMailer, sender_address: str) -> None:
        self._mailer = mailer
        self._sender_address = sender_address

    def send_first_access_email(self, *, email: str, temporary_password: str) -> None:
        message = EmailMessage()
        message["Subject"] = "Primeiro acesso - SURA"
        message["From"] = self._sender_address
        message["To"] = email
        message.set_content(render_first_access_email_text(temporary_password=temporary_password))
        message.add_alternative(
            render_first_access_email_html(temporary_password=temporary_password),
            subtype="html",
        )

        self._mailer.send(message)


class NoOpFirstAccessEmailSender:
    """Descarta o e-mail, como o no-op do reset; proibido em producao."""

    def send_first_access_email(self, *, email: str, temporary_password: str) -> None:
        del email, temporary_password
