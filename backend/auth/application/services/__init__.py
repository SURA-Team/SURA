"""Application services for the auth module.

Mantém o caso de uso principal de autenticação acessível a partir do pacote de
serviços da camada de aplicação.
"""

from backend.auth.application.services.auth_service import (
    AUTH_LOGIN_FAILED_CODE,
    AUTH_LOGIN_FAILED_MESSAGE,
    AUTH_REFRESH_FAILED_CODE,
    AUTH_REFRESH_FAILED_MESSAGE,
    AuthService,
)

__all__ = [
    "AUTH_LOGIN_FAILED_CODE",
    "AUTH_LOGIN_FAILED_MESSAGE",
    "AUTH_REFRESH_FAILED_CODE",
    "AUTH_REFRESH_FAILED_MESSAGE",
    "AuthService",
]
