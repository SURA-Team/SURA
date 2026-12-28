"""Porta do e-mail de aviso de bloqueio do login (SPEC-003, FR-016, R7)."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol


class LoginLockoutEmailSender(Protocol):
    """Avisa a pessoa que o login dela foi bloqueado e orienta a redefinir a senha.

    O e-mail nunca leva senha, token nem codigo de recuperacao (FR-016). O envio roda
    depois da resposta do login, para nao revelar pelo tempo se a conta existe (R7).
    """

    def send_login_lockout_notice(
        self, *, email: str, blocked_until: datetime
    ) -> None: ...
