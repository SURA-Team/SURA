"""Repositorios concretos em memoria para desenvolvimento e testes."""

from auth_api.infrastructure.repositories.in_memory_audit_repository import (
    InMemoryAuditRepository,
)
from auth_api.infrastructure.repositories.in_memory_rate_limiter import InMemoryRateLimiter
from auth_api.infrastructure.repositories.in_memory_refresh_token_repository import (
    InMemoryRefreshTokenRepository,
)
from auth_api.infrastructure.repositories.in_memory_session_repository import (
    InMemorySessionRepository,
)
from auth_api.infrastructure.repositories.in_memory_user_repository import InMemoryUserRepository
from auth_api.infrastructure.repositories.postgres_audit_repository import PostgresAuditRepository
from auth_api.infrastructure.repositories.postgres_refresh_token_repository import (
    PostgresRefreshTokenRepository,
)
from auth_api.infrastructure.repositories.postgres_session_repository import (
    PostgresSessionRepository,
)
from auth_api.infrastructure.repositories.postgres_user_repository import PostgresUserRepository
from auth_api.infrastructure.repositories.redis_rate_limiter import RedisRateLimiter

__all__ = [
    "InMemoryAuditRepository",
    "InMemoryRateLimiter",
    "InMemoryRefreshTokenRepository",
    "InMemorySessionRepository",
    "InMemoryUserRepository",
    "PostgresAuditRepository",
    "PostgresRefreshTokenRepository",
    "PostgresSessionRepository",
    "PostgresUserRepository",
    "RedisRateLimiter",
]
