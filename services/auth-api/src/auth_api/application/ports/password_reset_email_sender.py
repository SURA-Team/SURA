"""Port de envio de e-mail para reset de senha."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol


class PasswordResetEmailSender(Protocol):
    """Contrato minimo para enviar por e-mail o codigo de seis digitos (ADR-014)."""

    def send_password_reset_code(
        self,
        *,
        email: str,
        code: str,
        expires_at: datetime,
    ) -> None: ...
