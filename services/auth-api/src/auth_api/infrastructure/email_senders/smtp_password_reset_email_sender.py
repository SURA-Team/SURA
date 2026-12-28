"""Envio real de e-mail de reset de senha via SMTP (ex.: Mailpit local)."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from datetime import datetime
from email.message import EmailMessage
from typing import Any

from auth_api.infrastructure.email_senders.email_layout import build_message
from auth_api.infrastructure.email_senders.password_reset_email_templates import (
    PASSWORD_RESET_EMAIL_IMAGES,
    PASSWORD_RESET_EMAIL_SUBJECT,
    render_password_reset_email_html,
    render_password_reset_email_text,
)
from auth_api.infrastructure.email_senders.smtp_mailer import SmtpMailer


class SmtpPasswordResetEmailSender:
    """Monta e envia, via SMTP, o e-mail com o codigo de seis digitos (ADR-014)."""

    def __init__(
        self,
        *,
        host: str,
        port: int,
        sender_address: str,
        username: str = "",
        password: str = "",
        use_tls: bool = False,
        starttls: bool = False,
        timeout_seconds: int,
        client_factory: Callable[[], AbstractContextManager[Any]] | None = None,
    ) -> None:
        self._sender_address = sender_address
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

    def send_password_reset_code(
        self,
        *,
        email: str,
        code: str,
        expires_at: datetime,
    ) -> None:
        # A validade vai no texto do e-mail como os 10 minutos do ADR-014.
        del expires_at
        self._mailer.send(self._build_message(email=email, code=code))

    def _build_message(self, *, email: str, code: str) -> EmailMessage:
        return build_message(
            subject=PASSWORD_RESET_EMAIL_SUBJECT,
            sender=self._sender_address,
            recipient=email,
            text=render_password_reset_email_text(code=code),
            html=render_password_reset_email_html(code=code),
            images=PASSWORD_RESET_EMAIL_IMAGES,
        )
