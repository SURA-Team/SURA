"""Repositorios concretos em memoria para desenvolvimento e testes."""

from auth_api.infrastructure.repositories.in_memory_audit_repository import (
    InMemoryAuditRepository,
)
from auth_api.infrastructure.repositories.in_memory_authorization_cache import (
    InMemoryAuthorizationCache,
)
from auth_api.infrastructure.repositories.in_memory_device_repository import (
    InMemoryDeviceRepository,
)
from auth_api.infrastructure.repositories.in_memory_password_reset_token_repository import (
    InMemoryPasswordResetTokenRepository,
)
from auth_api.infrastructure.repositories.in_memory_rate_limiter import (
    InMemoryRateLimiter,
)
from auth_api.infrastructure.repositories.in_memory_refresh_token_repository import (
    InMemoryRefreshTokenRepository,
)
from auth_api.infrastructure.repositories.in_memory_session_refresh_unit import (
    InMemorySessionRefreshUnit,
)
from auth_api.infrastructure.repositories.in_memory_session_repository import (
    InMemorySessionRepository,
)
from auth_api.infrastructure.repositories.in_memory_user_repository import (
    InMemoryUserRepository,
)
from auth_api.infrastructure.repositories.postgres_audit_repository import (
    PostgresAuditRepository,
)
from auth_api.infrastructure.repositories.postgres_device_repository import (
    PostgresDeviceRepository,
)
from auth_api.infrastructure.repositories.postgres_password_reset_token_repository import (
    PostgresPasswordResetTokenRepository,
)
from auth_api.infrastructure.repositories.postgres_refresh_token_repository import (
    PostgresRefreshTokenRepository,
)
from auth_api.infrastructure.repositories.postgres_session_refresh_unit import (
    PostgresSessionRefreshUnit,
)
from auth_api.infrastructure.repositories.postgres_session_repository import (
    PostgresSessionRepository,
)
from auth_api.infrastructure.repositories.postgres_user_repository import (
    PostgresUserRepository,
)
from auth_api.infrastructure.repositories.redis_authorization_cache import (
    RedisAuthorizationCache,
)
from auth_api.infrastructure.repositories.redis_rate_limiter import RedisRateLimiter
from auth_api.infrastructure.repositories.session_refresh_unit_factory import (
    build_session_refresh_unit,
)

__all__ = [
    "InMemoryAuditRepository",
    "InMemoryAuthorizationCache",
    "InMemoryDeviceRepository",
    "InMemoryPasswordResetTokenRepository",
    "InMemoryRateLimiter",
    "InMemoryRefreshTokenRepository",
    "InMemorySessionRefreshUnit",
    "InMemorySessionRepository",
    "InMemoryUserRepository",
    "PostgresAuditRepository",
    "PostgresDeviceRepository",
    "PostgresPasswordResetTokenRepository",
    "PostgresRefreshTokenRepository",
    "PostgresSessionRefreshUnit",
    "PostgresSessionRepository",
    "PostgresUserRepository",
    "RedisAuthorizationCache",
    "RedisRateLimiter",
    "build_session_refresh_unit",
]
