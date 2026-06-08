"""Envio real de e-mail de reset de senha via SMTP (ex.: Mailpit local)."""

from __future__ import annotations

import smtplib
from collections.abc import Callable
from contextlib import AbstractContextManager
from datetime import datetime
from email.message import EmailMessage
from typing import Any

from auth_api.infrastructure.email_senders.password_reset_email_templates import (
    render_password_reset_email_html,
    render_password_reset_email_text,
)


class SmtpPasswordResetEmailSender:
    """Monta e envia, via smtplib (stdlib), o e-mail com o link de reset e o token bruto."""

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
        self._host = host
        self._port = port
        self._sender_address = sender_address
        self._reset_url_base = reset_url_base
        self._username = username
        self._password = password
        self._use_tls = use_tls
        self._starttls = starttls
        self._timeout_seconds = timeout_seconds
        self._client_factory = client_factory or self._connect

    def send_password_reset_email(
        self,
        *,
        email: str,
        raw_token: str,
        expires_at: datetime,
    ) -> None:
        message = self._build_message(email=email, raw_token=raw_token, expires_at=expires_at)

        with self._client_factory() as client:
            if self._starttls and not self._use_tls:
                client.starttls()

            if self._username:
                client.login(self._username, self._password)

            client.send_message(message)

    def _connect(self) -> smtplib.SMTP:
        client_class = smtplib.SMTP_SSL if self._use_tls else smtplib.SMTP

        return client_class(self._host, self._port, timeout=self._timeout_seconds)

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
