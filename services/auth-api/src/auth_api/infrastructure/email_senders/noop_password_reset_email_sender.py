"""Envio no-op de e-mail para reset de senha em desenvolvimento/testes."""

from __future__ import annotations

from datetime import datetime


class NoOpPasswordResetEmailSender:
    """Recebe o codigo e descarta sem integrar provedor externo de e-mail."""

    def send_password_reset_code(
        self,
        *,
        email: str,
        code: str,
        expires_at: datetime,
    ) -> None:
        del email, code, expires_at
