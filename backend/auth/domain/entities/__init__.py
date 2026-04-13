"""Domain entities for the auth module.

Reexporta os tipos centrais do domínio para facilitar navegação e imports mais
curtos dentro do próprio módulo `auth`.
"""

from backend.auth.domain.entities.user import User, UserStatus

__all__ = ["User", "UserStatus"]
