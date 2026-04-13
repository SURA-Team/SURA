"""Compatibility wrapper for the auth token service.

Mantém compatibilidade com o caminho legado até que o consumo do serviço de
token seja totalmente internalizado no módulo `auth`.
"""

from backend.auth.infrastructure.security.token_service import JwtTokenService

__all__ = ["JwtTokenService"]
