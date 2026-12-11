"""Aviso de bloqueio do login por SMTP, como os demais e-mails (SPEC-003, T017)."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from datetime import datetime
from typing import Any

from auth_api.infrastructure.email_senders.email_layout import build_message
from auth_api.infrastructure.email_senders.login_lockout_email_templates import (
    LOGIN_LOCKOUT_EMAIL_IMAGES,
    LOGIN_LOCKOUT_EMAIL_SUBJECT,
    render_login_lockout_email_html,
    render_login_lockout_email_text,
)
from auth_api.infrastructure.email_senders.smtp_mailer import SmtpMailer


class SmtpLoginLockoutEmailSender:
    """Monta e envia, via SMTP, o aviso de bloqueio (FR-016)."""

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

    def send_login_lockout_notice(self, *, email: str, blocked_until: datetime) -> None:
        # O texto fala em "alguns minutos": o horario exato dependeria do fuso de quem le.
        del blocked_until
        self._mailer.send(
            build_message(
                subject=LOGIN_LOCKOUT_EMAIL_SUBJECT,
                sender=self._sender_address,
                recipient=email,
                text=render_login_lockout_email_text(),
                html=render_login_lockout_email_html(),
                images=LOGIN_LOCKOUT_EMAIL_IMAGES,
            )
        )
