"""Configuracao central do modulo de autenticacao."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping

DEFAULT_ACCESS_TOKEN_TTL_SECONDS = 900
DEFAULT_REFRESH_TOKEN_TTL_SECONDS = 86400
DEFAULT_SESSION_TTL_SECONDS = 3600
DEFAULT_SESSION_ACTIVITY_PROMPT_AFTER_SECONDS = 2700
DEFAULT_JWT_ALGORITHM = "HS256"
DEFAULT_REFRESH_ROTATION_ENABLED = True
DEFAULT_JWT_SECRET = "dev-only-jwt-secret"
DEFAULT_REFRESH_SECRET = "dev-only-refresh-secret"
DEFAULT_RATE_LIMIT_BACKEND = "redis"
DEFAULT_REDIS_URL = "redis://localhost:6379/0"
DEFAULT_LOGIN_RATE_LIMIT_MAX_REQUESTS = 5
DEFAULT_LOGIN_RATE_LIMIT_WINDOW_SECONDS = 60
DEFAULT_REFRESH_RATE_LIMIT_MAX_REQUESTS = 10
DEFAULT_REFRESH_RATE_LIMIT_WINDOW_SECONDS = 60
DEFAULT_CONFIRM_ACTIVITY_RATE_LIMIT_MAX_REQUESTS = 10
DEFAULT_CONFIRM_ACTIVITY_RATE_LIMIT_WINDOW_SECONDS = 60
DEFAULT_REFRESH_IP_RATE_LIMIT_MAX_REQUESTS = 30
DEFAULT_REFRESH_IP_RATE_LIMIT_WINDOW_SECONDS = 60
DEFAULT_CONFIRM_ACTIVITY_IP_RATE_LIMIT_MAX_REQUESTS = 30
DEFAULT_CONFIRM_ACTIVITY_IP_RATE_LIMIT_WINDOW_SECONDS = 60


@dataclass(frozen=True)
class AuthSettings:
    """Valores de configuracao usados por tokens e sessao."""

    access_token_ttl_seconds: int = DEFAULT_ACCESS_TOKEN_TTL_SECONDS
    refresh_token_ttl_seconds: int = DEFAULT_REFRESH_TOKEN_TTL_SECONDS
    session_ttl_seconds: int = DEFAULT_SESSION_TTL_SECONDS
    session_activity_prompt_after_seconds: int = DEFAULT_SESSION_ACTIVITY_PROMPT_AFTER_SECONDS
    jwt_secret: str = DEFAULT_JWT_SECRET
    refresh_secret: str = DEFAULT_REFRESH_SECRET
    jwt_algorithm: str = DEFAULT_JWT_ALGORITHM
    refresh_rotation_enabled: bool = DEFAULT_REFRESH_ROTATION_ENABLED
    rate_limit_backend: str = DEFAULT_RATE_LIMIT_BACKEND
    redis_url: str = DEFAULT_REDIS_URL
    login_rate_limit_max_requests: int = DEFAULT_LOGIN_RATE_LIMIT_MAX_REQUESTS
    login_rate_limit_window_seconds: int = DEFAULT_LOGIN_RATE_LIMIT_WINDOW_SECONDS
    refresh_rate_limit_max_requests: int = DEFAULT_REFRESH_RATE_LIMIT_MAX_REQUESTS
    refresh_rate_limit_window_seconds: int = DEFAULT_REFRESH_RATE_LIMIT_WINDOW_SECONDS
    confirm_activity_rate_limit_max_requests: int = DEFAULT_CONFIRM_ACTIVITY_RATE_LIMIT_MAX_REQUESTS
    confirm_activity_rate_limit_window_seconds: int = DEFAULT_CONFIRM_ACTIVITY_RATE_LIMIT_WINDOW_SECONDS
    refresh_ip_rate_limit_max_requests: int = DEFAULT_REFRESH_IP_RATE_LIMIT_MAX_REQUESTS
    refresh_ip_rate_limit_window_seconds: int = DEFAULT_REFRESH_IP_RATE_LIMIT_WINDOW_SECONDS
    confirm_activity_ip_rate_limit_max_requests: int = DEFAULT_CONFIRM_ACTIVITY_IP_RATE_LIMIT_MAX_REQUESTS
    confirm_activity_ip_rate_limit_window_seconds: int = (
        DEFAULT_CONFIRM_ACTIVITY_IP_RATE_LIMIT_WINDOW_SECONDS
    )


def load_auth_settings(env: Mapping[str, str] | None = None) -> AuthSettings:
    """Carrega configuracoes a partir de variaveis de ambiente."""

    source = os.environ if env is None else env

    return AuthSettings(
        access_token_ttl_seconds=_read_positive_int(
            source,
            "ACCESS_TOKEN_TTL_SECONDS",
            DEFAULT_ACCESS_TOKEN_TTL_SECONDS,
        ),
        refresh_token_ttl_seconds=_read_positive_int(
            source,
            "REFRESH_TOKEN_TTL_SECONDS",
            DEFAULT_REFRESH_TOKEN_TTL_SECONDS,
        ),
        session_ttl_seconds=_read_positive_int(
            source,
            "SESSION_TTL_SECONDS",
            DEFAULT_SESSION_TTL_SECONDS,
        ),
        session_activity_prompt_after_seconds=_read_positive_int(
            source,
            "SESSION_ACTIVITY_PROMPT_AFTER_SECONDS",
            DEFAULT_SESSION_ACTIVITY_PROMPT_AFTER_SECONDS,
        ),
        jwt_secret=_read_string(source, "JWT_SECRET", DEFAULT_JWT_SECRET),
        refresh_secret=_read_string(source, "REFRESH_SECRET", DEFAULT_REFRESH_SECRET),
        jwt_algorithm=_read_string(source, "JWT_ALGORITHM", DEFAULT_JWT_ALGORITHM),
        refresh_rotation_enabled=_read_bool(
            source,
            "REFRESH_ROTATION_ENABLED",
            DEFAULT_REFRESH_ROTATION_ENABLED,
        ),
        rate_limit_backend=_read_rate_limit_backend(source),
        redis_url=_read_string(source, "REDIS_URL", DEFAULT_REDIS_URL),
        login_rate_limit_max_requests=_read_positive_int(
            source,
            "LOGIN_RATE_LIMIT_MAX_REQUESTS",
            DEFAULT_LOGIN_RATE_LIMIT_MAX_REQUESTS,
        ),
        login_rate_limit_window_seconds=_read_positive_int(
            source,
            "LOGIN_RATE_LIMIT_WINDOW_SECONDS",
            DEFAULT_LOGIN_RATE_LIMIT_WINDOW_SECONDS,
        ),
        refresh_rate_limit_max_requests=_read_positive_int(
            source,
            "REFRESH_RATE_LIMIT_MAX_REQUESTS",
            DEFAULT_REFRESH_RATE_LIMIT_MAX_REQUESTS,
        ),
        refresh_rate_limit_window_seconds=_read_positive_int(
            source,
            "REFRESH_RATE_LIMIT_WINDOW_SECONDS",
            DEFAULT_REFRESH_RATE_LIMIT_WINDOW_SECONDS,
        ),
        confirm_activity_rate_limit_max_requests=_read_positive_int(
            source,
            "CONFIRM_ACTIVITY_RATE_LIMIT_MAX_REQUESTS",
            DEFAULT_CONFIRM_ACTIVITY_RATE_LIMIT_MAX_REQUESTS,
        ),
        confirm_activity_rate_limit_window_seconds=_read_positive_int(
            source,
            "CONFIRM_ACTIVITY_RATE_LIMIT_WINDOW_SECONDS",
            DEFAULT_CONFIRM_ACTIVITY_RATE_LIMIT_WINDOW_SECONDS,
        ),
        refresh_ip_rate_limit_max_requests=_read_positive_int(
            source,
            "REFRESH_IP_RATE_LIMIT_MAX_REQUESTS",
            DEFAULT_REFRESH_IP_RATE_LIMIT_MAX_REQUESTS,
        ),
        refresh_ip_rate_limit_window_seconds=_read_positive_int(
            source,
            "REFRESH_IP_RATE_LIMIT_WINDOW_SECONDS",
            DEFAULT_REFRESH_IP_RATE_LIMIT_WINDOW_SECONDS,
        ),
        confirm_activity_ip_rate_limit_max_requests=_read_positive_int(
            source,
            "CONFIRM_ACTIVITY_IP_RATE_LIMIT_MAX_REQUESTS",
            DEFAULT_CONFIRM_ACTIVITY_IP_RATE_LIMIT_MAX_REQUESTS,
        ),
        confirm_activity_ip_rate_limit_window_seconds=_read_positive_int(
            source,
            "CONFIRM_ACTIVITY_IP_RATE_LIMIT_WINDOW_SECONDS",
            DEFAULT_CONFIRM_ACTIVITY_IP_RATE_LIMIT_WINDOW_SECONDS,
        ),
    )


def _read_string(source: Mapping[str, str], name: str, default: str) -> str:
    raw_value = source.get(name)

    if raw_value is None or not raw_value.strip():
        return default

    return raw_value.strip()


def _read_positive_int(source: Mapping[str, str], name: str, default: int) -> int:
    raw_value = source.get(name)

    if raw_value is None or not raw_value.strip():
        return default

    try:
        value = int(raw_value)
    except ValueError as exc:
        raise ValueError(f"{name} deve ser um inteiro positivo.") from exc

    if value <= 0:
        raise ValueError(f"{name} deve ser um inteiro positivo.")

    return value


def _read_bool(source: Mapping[str, str], name: str, default: bool) -> bool:
    raw_value = source.get(name)

    if raw_value is None or not raw_value.strip():
        return default

    normalized_value = raw_value.strip().lower()

    if normalized_value in {"1", "true", "yes", "y", "on"}:
        return True

    if normalized_value in {"0", "false", "no", "n", "off"}:
        return False

    raise ValueError(f"{name} deve ser booleano.")


def _read_rate_limit_backend(source: Mapping[str, str]) -> str:
    backend = _read_string(source, "RATE_LIMIT_BACKEND", DEFAULT_RATE_LIMIT_BACKEND).lower()

    if backend in {"memory", "redis"}:
        return backend

    raise ValueError("RATE_LIMIT_BACKEND deve ser 'memory' ou 'redis'.")
