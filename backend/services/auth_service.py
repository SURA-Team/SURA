"""Compatibility wrapper for the auth application service.

O serviço real foi movido para a camada de aplicação do módulo `auth`. Este
wrapper evita quebra de imports externos enquanto a migração é consolidada.
"""

from backend.auth.application.services.auth_service import (
    AUTH_LOGIN_FAILED_CODE,
    AUTH_LOGIN_FAILED_MESSAGE,
    AuthService,
)

__all__ = ["AUTH_LOGIN_FAILED_CODE", "AUTH_LOGIN_FAILED_MESSAGE", "AuthService"]
