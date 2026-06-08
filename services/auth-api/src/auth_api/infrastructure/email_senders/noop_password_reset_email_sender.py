"""Envio no-op de e-mail para reset de senha em desenvolvimento/testes."""

from __future__ import annotations

from datetime import datetime


class NoOpPasswordResetEmailSender:
    """Recebe o token bruto e descarta sem integrar provedor externo de e-mail."""

    def send_password_reset_email(
        self,
        *,
        email: str,
        raw_token: str,
        expires_at: datetime,
    ) -> None:
        del email, raw_token, expires_at
