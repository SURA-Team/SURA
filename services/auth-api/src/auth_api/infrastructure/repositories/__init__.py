"""Repositorios concretos em memoria para desenvolvimento e testes."""

from auth_api.infrastructure.repositories.in_memory_audit_repository import (
    InMemoryAuditRepository,
)
from auth_api.infrastructure.repositories.in_memory_authorization_cache import (
    InMemoryAuthorizationCache,
)
from auth_api.infrastructure.repositories.in_memory_credential_repository import (
    InMemoryCredentialRepository,
)
from auth_api.infrastructure.repositories.in_memory_device_repository import (
    InMemoryDeviceRepository,
)
from auth_api.infrastructure.repositories.in_memory_password_change_unit import (
    InMemoryPasswordChangeUnit,
)
from auth_api.infrastructure.repositories.in_memory_password_code_failure_counter import (
    InMemoryPasswordCodeFailureCounter,
)
from auth_api.infrastructure.repositories.in_memory_password_reset_request_repository import (
    InMemoryPasswordResetRequestRepository,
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
from auth_api.infrastructure.repositories.in_memory_temporary_password_repository import (
    InMemoryTemporaryPasswordRepository,
)
from auth_api.infrastructure.repositories.in_memory_user_repository import (
    InMemoryUserRepository,
)
from auth_api.infrastructure.repositories.postgres_credential_repository import (
    PostgresCredentialRepository,
)
from auth_api.infrastructure.repositories.postgres_device_repository import (
    PostgresDeviceRepository,
)
from auth_api.infrastructure.repositories.postgres_password_change_unit import (
    PostgresPasswordChangeUnit,
)
from auth_api.infrastructure.repositories.postgres_password_reset_request_repository import (
    PostgresPasswordResetRequestRepository,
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
from auth_api.infrastructure.repositories.postgres_temporary_password_repository import (
    PostgresTemporaryPasswordRepository,
)
from auth_api.infrastructure.repositories.redis_authorization_cache import (
    RedisAuthorizationCache,
)
from auth_api.infrastructure.repositories.redis_password_code_failure_counter import (
    RedisPasswordCodeFailureCounter,
)
from auth_api.infrastructure.repositories.redis_rate_limiter import RedisRateLimiter
from auth_api.infrastructure.repositories.session_refresh_unit_factory import (
    build_session_refresh_unit,
)
from auth_api.infrastructure.repositories.stdout_audit_repository import (
    StdoutAuditRepository,
)

__all__ = [
    "InMemoryAuditRepository",
    "InMemoryAuthorizationCache",
    "InMemoryCredentialRepository",
    "InMemoryDeviceRepository",
    "InMemoryPasswordChangeUnit",
    "InMemoryPasswordCodeFailureCounter",
    "InMemoryPasswordResetRequestRepository",
    "InMemoryRateLimiter",
    "InMemoryRefreshTokenRepository",
    "InMemorySessionRefreshUnit",
    "InMemorySessionRepository",
    "InMemoryTemporaryPasswordRepository",
    "InMemoryUserRepository",
    "PostgresCredentialRepository",
    "PostgresDeviceRepository",
    "PostgresPasswordChangeUnit",
    "PostgresPasswordResetRequestRepository",
    "PostgresRefreshTokenRepository",
    "PostgresSessionRefreshUnit",
    "PostgresSessionRepository",
    "PostgresTemporaryPasswordRepository",
    "RedisAuthorizationCache",
    "RedisPasswordCodeFailureCounter",
    "RedisRateLimiter",
    "StdoutAuditRepository",
    "build_session_refresh_unit",
]
