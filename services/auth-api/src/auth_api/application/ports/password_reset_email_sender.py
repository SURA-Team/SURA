"""Port de envio de e-mail para reset de senha."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol


class PasswordResetEmailSender(Protocol):
    """Contrato minimo para envio do token bruto de reset por e-mail."""

    def send_password_reset_email(
        self,
        *,
        email: str,
        raw_token: str,
        expires_at: datetime,
    ) -> None: ...
