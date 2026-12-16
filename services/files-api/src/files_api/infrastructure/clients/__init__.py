"""Clientes de dependencias externas do files-api."""

from files_api.infrastructure.clients.auth_api_permission_resolver import (
    AuthApiPermissionResolver,
)
from files_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)
from files_api.infrastructure.clients.users_api_lookup import UsersApiLookupClient

__all__ = [
    "AuthApiPermissionResolver",
    "CircuitBreaker",
    "CircuitOpenError",
    "UsersApiLookupClient",
]
