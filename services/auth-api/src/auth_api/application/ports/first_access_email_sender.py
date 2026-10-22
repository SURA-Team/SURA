"""Port do e-mail de primeiro acesso, com a senha temporaria do convite (ADR-026)."""

from __future__ import annotations

from typing import Protocol


class FirstAccessEmailSender(Protocol):
    """Envia a senha temporaria em texto claro; levanta excecao se o envio nao for aceito."""

    def send_first_access_email(self, *, email: str, temporary_password: str) -> None: ...
