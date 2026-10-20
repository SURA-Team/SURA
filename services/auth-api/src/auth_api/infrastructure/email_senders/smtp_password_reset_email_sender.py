"""Envio real de e-mail de reset de senha via SMTP (ex.: Mailpit local)."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from datetime import datetime
from email.message import EmailMessage
from typing import Any

from auth_api.infrastructure.email_senders.password_reset_email_templates import (
    render_password_reset_email_html,
    render_password_reset_email_text,
)
from auth_api.infrastructure.email_senders.smtp_mailer import SmtpMailer


class SmtpPasswordResetEmailSender:
    """Monta e envia, via SMTP, o e-mail com o link de reset e o token bruto."""

    def __init__(
        self,
        *,
        host: str,
        port: int,
        sender_address: str,
        reset_url_base: str,
        username: str = "",
        password: str = "",
        use_tls: bool = False,
        starttls: bool = False,
        timeout_seconds: int,
        client_factory: Callable[[], AbstractContextManager[Any]] | None = None,
    ) -> None:
        self._sender_address = sender_address
        self._reset_url_base = reset_url_base
        self._mailer = SmtpMailer(
            host=host,
            port=port,
            username=username,
            password=password,
            use_tls=use_tls,
            starttls=starttls,
            timeout_seconds=timeout_seconds,
            client_factory=client_factory,
        )

    def send_password_reset_email(
        self,
        *,
        email: str,
        raw_token: str,
        expires_at: datetime,
    ) -> None:
        self._mailer.send(self._build_message(email=email, raw_token=raw_token, expires_at=expires_at))

    def _build_message(self, *, email: str, raw_token: str, expires_at: datetime) -> EmailMessage:
        reset_link = f"{self._reset_url_base}?token={raw_token}"
        message = EmailMessage()
        message["Subject"] = "Redefinicao de senha - SURA"
        message["From"] = self._sender_address
        message["To"] = email
        message.set_content(
            render_password_reset_email_text(reset_link=reset_link)
        )
        message.add_alternative(
            render_password_reset_email_html(reset_link=reset_link),
            subtype="html",
        )

        return message
