"""Compatibility wrapper for the auth password service.

Mantém o caminho antigo disponível enquanto a implementação concreta de senha
passa a residir em `backend.auth.infrastructure.security`.
"""

from backend.auth.infrastructure.security.password_service import PasswordService

__all__ = ["PasswordService"]
