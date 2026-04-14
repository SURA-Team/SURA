"""Compatibility wrapper for the auth user entity.

Este arquivo permanece fora do módulo `auth` apenas para preservar imports
legados durante a migração estrutural. A implementação real do domínio agora
vive em `backend.auth.domain.entities.user`.
"""

from backend.auth.domain.entities.user import User, UserStatus

__all__ = ["User", "UserStatus"]
