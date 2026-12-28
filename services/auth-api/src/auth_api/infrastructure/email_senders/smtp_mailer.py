"""Conexao e envio SMTP comuns aos e-mails do auth-api (ex.: Mailpit local, ADR-026)."""

from __future__ import annotations

import smtplib
from collections.abc import Callable
from contextlib import AbstractContextManager
from email.message import EmailMessage
from typing import Any


class SmtpMailer:
    """Envia uma mensagem pronta via smtplib (stdlib), com TLS implicito ou STARTTLS."""

    def __init__(
        self,
        *,
        host: str,
        port: int,
        username: str = "",
        password: str = "",
        use_tls: bool = False,
        starttls: bool = False,
        timeout_seconds: int,
        client_factory: Callable[[], AbstractContextManager[Any]] | None = None,
    ) -> None:
        self._host = host
        self._port = port
        self._username = username
        self._password = password
        self._use_tls = use_tls
        self._starttls = starttls
        self._timeout_seconds = timeout_seconds
        self._client_factory = client_factory or self._connect

    def send(self, message: EmailMessage) -> None:
        with self._client_factory() as client:
            if self._starttls and not self._use_tls:
                client.starttls()

            if self._username:
                client.login(self._username, self._password)

            client.send_message(message)

    def _connect(self) -> smtplib.SMTP:
        client_class = smtplib.SMTP_SSL if self._use_tls else smtplib.SMTP

        return client_class(self._host, self._port, timeout=self._timeout_seconds)
